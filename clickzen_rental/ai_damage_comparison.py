
import base64
import io
import mimetypes
import os
import re

import frappe
import requests
from PIL import Image


OLLAMA_URL = "http://127.0.0.1:11434/api/chat"
OLLAMA_MODEL = "qwen2.5vl:3b"

MAX_IMAGE_SIZE = 10 * 1024 * 1024
IMAGE_SIZE = (512, 512)


def get_attached_image(row, booking, fieldname):
    """Read and compress an attached equipment photograph."""

    photo_url = row.get(fieldname)

    if not photo_url:
        frappe.throw(
            f"Please upload {fieldname.replace('_', ' ')}."
        )

    files = frappe.get_all(
        "File",
        filters={
            "file_url": photo_url,
            "attached_to_doctype": "Rental Booking",
            "attached_to_name": booking.name,
            "attached_to_field": fieldname,
        },
        fields=["name"],
        order_by="modified desc",
        limit=1,
    )

    if not files:
        frappe.throw(
            "Could not verify the uploaded image attachment."
        )

    file_doc = frappe.get_doc("File", files[0].name)

    if file_doc.is_remote_file:
        frappe.throw("Remote image URLs are not supported.")

    content_type = file_doc.get("content_type") or mimetypes.guess_type(
        file_doc.file_name
    )[0]

    if not content_type or not content_type.startswith("image/"):
        frappe.throw("The uploaded file must be an image.")

    file_path = file_doc.get_full_path()

    if not os.path.isfile(file_path):
        frappe.throw("Image file could not be found on the server.")

    if os.path.getsize(file_path) > MAX_IMAGE_SIZE:
        frappe.throw("Each image must be smaller than 10 MB.")

    try:
        with Image.open(file_path) as image:
            image = image.convert("RGB")
            image.thumbnail(IMAGE_SIZE)

            buffer = io.BytesIO()

            image.save(
                buffer,
                format="JPEG",
                quality=70,
                optimize=True,
            )

            return base64.b64encode(
                buffer.getvalue()
            ).decode("utf-8")

    except Exception:
        frappe.throw(
            "Could not process the uploaded equipment image."
        )


def extract_ai_result(result):
    """Extract only classification and actual damage location."""

    classification_match = re.search(
        r"Classification\s*:\s*([A-Z_]+)",
        result,
        re.IGNORECASE,
    )

    location_match = re.search(
        r"Location\s*:\s*(.*)",
        result,
        re.IGNORECASE,
    )

    valid_classifications = {
        "POSSIBLE_NEW_DAMAGE",
        "NO_VISIBLE_CHANGE",
        "MANUAL_INSPECTION_REQUIRED",
    }

    classification = (
        classification_match.group(1).strip().upper()
        if classification_match
        else "MANUAL_INSPECTION_REQUIRED"
    )

    if classification not in valid_classifications:
        classification = "MANUAL_INSPECTION_REQUIRED"

    location = (
        location_match.group(1).strip()
        if location_match
        else "Not determined"
    )

    # Do not accept generic prompt instructions as locations.
    invalid_locations = {
        "short equipment area name",
        "equipment area name",
        "exact damaged physical part",
        "not applicable",
        "not determined",
    }

    if location.lower() in invalid_locations:
        if classification == "NO_VISIBLE_CHANGE":
            location = "Not applicable"
        else:
            location = "Not determined"

    if classification == "NO_VISIBLE_CHANGE":
        location = "Not applicable"

    if classification == "MANUAL_INSPECTION_REQUIRED":
        location = "Not determined"

    if not location:
        location = "Not determined"

    return (
        f"Classification: {classification}\n"
        f"Location: {location}"
    )


@frappe.whitelist()
def analyze_equipment_damage(rental_booking_item):
    """Compare checkout and check-in photographs."""

    row = frappe.get_doc(
        "Rental Booking Item",
        rental_booking_item,
    )

    if (
        row.parenttype != "Rental Booking"
        or row.parentfield != "rental_items"
    ):
        frappe.throw("Invalid Rental Booking Item.")

    booking = frappe.get_doc(
        "Rental Booking",
        row.parent,
    )

    booking.check_permission("write")

    checkout_image = get_attached_image(
        row,
        booking,
        "checkout_photo",
    )

    checkin_image = get_attached_image(
        row,
        booking,
        "checkin_photo",
    )

    prompt = """
You are an equipment damage inspection assistant.

Compare TWO photographs of the SAME rental equipment.

IMAGE 1 = CHECKOUT PHOTO (before rental).
IMAGE 2 = CHECK-IN PHOTO (after rental).

Your task is to identify only NEW or WORSENED physical damage.

Look carefully for:
- New scratches
- New cracks
- New dents
- Broken parts
- Other visible physical damage

CLASSIFICATION:

1. POSSIBLE_NEW_DAMAGE:
A new or worsened physical damage is visible in image 2
but was not visible in the matching area of image 1.

2. NO_VISIBLE_CHANGE:
The matching visible areas show no new or worsened damage.

3. MANUAL_INSPECTION_REQUIRED:
Images are blurry, angles are different, or comparison
is not reliable.

LOCATION RULES:

- Give the ACTUAL NAME of the physical equipment part
  where new damage is visible.
- Examples: Camera grip, LCD screen, camera body,
  lens barrel, lens mount, battery compartment.
- These are examples only. Select the actual part
  visible in the photographs.
- Never return generic phrases such as
  "Short equipment area name".
- Never guess a location.
- If NO_VISIBLE_CHANGE, location must be Not applicable.
- If MANUAL_INSPECTION_REQUIRED, location must be Not determined.

Do not report unchanged existing damage.
Do not invent damage.
Do not decide damage charges or responsibility.

Return exactly TWO lines:

Classification: POSSIBLE_NEW_DAMAGE or NO_VISIBLE_CHANGE or MANUAL_INSPECTION_REQUIRED
Location: Actual damaged equipment part, Not applicable, or Not determined

No reasons, explanations, or additional text.
"""

    try:
        response = requests.post(
            OLLAMA_URL,
            json={
                "model": OLLAMA_MODEL,
                "messages": [
                    {
                        "role": "user",
                        "content": prompt,
                        "images": [
                            checkout_image,
                            checkin_image,
                        ],
                    }
                ],
                "stream": False,
                "keep_alive": "10m",
                "options": {
                    "temperature": 0,
                    "num_predict": 90,
                },
            },
            timeout=120,
        )

        response.raise_for_status()

        ollama_data = response.json()

        # AI performance logging
        frappe.log_error(
            title="AI Performance",
            message=frappe.as_json({
                "total_seconds": (
                    ollama_data.get("total_duration", 0) / 1e9
                ),
                "load_seconds": (
                    ollama_data.get("load_duration", 0) / 1e9
                ),
                "image_prompt_seconds": (
                    ollama_data.get("prompt_eval_duration", 0) / 1e9
                ),
                "response_seconds": (
                    ollama_data.get("eval_duration", 0) / 1e9
                ),
            }, indent=2)
        )

        message = ollama_data.get("message") or {}

        raw_result = (
            message.get("content") or ""
        ).strip()

        if not raw_result:
            result = (
                "Classification: MANUAL_INSPECTION_REQUIRED\n"
                "Location: Not determined"
            )
        else:
            result = extract_ai_result(raw_result)

    except requests.exceptions.Timeout:
        frappe.throw(
            "AI comparison timed out. Please try again."
        )

    except requests.exceptions.RequestException as error:
        frappe.log_error(
            title="Ollama Connection Error",
            message=str(error),
        )
        frappe.throw(
            "Could not connect to the local AI service."
        )

    except (KeyError, ValueError) as error:
        frappe.log_error(
            title="Ollama Response Error",
            message=str(error),
        )
        frappe.throw(
            "AI returned an invalid response."
        )

    # Save AI suggestion; employee verification remains pending.
    frappe.db.set_value(
        "Rental Booking Item",
        row.name,
        {
            "ai_analysis_result": result,
            "ai_verification_status": "Pending",
            "ai_verified_by": None,
            "ai_verified_on": None,
        },
    )

    return {
        "result": result,
        "verification_status": "Pending",
    }
