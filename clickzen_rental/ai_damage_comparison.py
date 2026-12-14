
import base64
import mimetypes
import os

import frappe
import requests
from PIL import Image


OLLAMA_URL = "http://127.0.0.1:11434/api/chat"
OLLAMA_MODEL = "qwen2.5vl:3b"
MAX_IMAGE_SIZE = 10 * 1024 * 1024


def get_attached_image(row, booking, fieldname):
    """Read an image attached to the Rental Booking Item."""

    photo_url = row.get(fieldname)

    if not photo_url:
        frappe.throw(f"Please upload {fieldname.replace('_', ' ')}.")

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
        frappe.throw("Could not verify the uploaded image attachment.")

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

    file_size = os.path.getsize(file_path)

    if file_size > MAX_IMAGE_SIZE:
        frappe.throw("Each image must be smaller than 10 MB.")

    try:
        with Image.open(file_path) as image:
            image = image.convert("RGB")
            image.thumbnail((768, 768))
            import io
            buffer = io.BytesIO()
            image.save(buffer, format="JPEG", quality=80, optimize=True)
            return base64.b64encode(buffer.getvalue()).decode("utf-8")
    except Exception:
        frappe.throw("Could not process the uploaded equipment image.")


@frappe.whitelist()
def analyze_equipment_damage(rental_booking_item):
    """Compare checkout and check-in equipment photographs."""

    row = frappe.get_doc("Rental Booking Item", rental_booking_item)

    if row.parenttype != "Rental Booking" or row.parentfield != "rental_items":
        frappe.throw("Invalid Rental Booking Item.")

    booking = frappe.get_doc("Rental Booking", row.parent)

    # Require write permission because the result is saved to the child row.
    booking.check_permission("write")

    checkout_image = get_attached_image(
        row, booking, "checkout_photo"
    )

    checkin_image = get_attached_image(
        row, booking, "checkin_photo"
    )

    prompt = """
You are comparing two photos of the same rental equipment.

IMAGE 1 = CHECKOUT (before rental).
IMAGE 2 = CHECK-IN (after rental).

Compare only areas that are clearly visible in both images.
Look for scratches, cracks, dents and other physical damage.

CLASSIFICATION RULES:
1. POSSIBLE_NEW_DAMAGE:
   A visible scratch, crack, dent or damage appears in image 2
   but is not visible in the corresponding area of image 1.
   Also use this when existing damage is visibly worse.

2. NO_VISIBLE_CHANGE:
   The compared visible areas are sufficiently clear and show
   no new or worsened damage. Existing unchanged scratches
   must not be reported as new damage.

3. MANUAL_INSPECTION_REQUIRED:
   Images are blurry, poorly lit, taken from significantly
   different angles, or do not show enough matching areas
   to make a reliable comparison.

Never invent damage. Never assume a mark is new without
comparing its location in both images. Do not decide charges
or who is responsible.

Return exactly this format:

Classification: POSSIBLE_NEW_DAMAGE or NO_VISIBLE_CHANGE or MANUAL_INSPECTION_REQUIRED
Reason: Brief explanation based on visible evidence.
Location: Exact visible equipment area, or Not applicable.

Employee verification is required.
"""

    try:
        response = requests.post(
            OLLAMA_URL,
            json={
                "model": OLLAMA_MODEL,
                "messages": [
                    {
                        "role": "user",
                        "content": (
                            "IMAGE 1 is the CHECKOUT photo (before rental). "
                            "IMAGE 2 is the CHECK-IN photo (after rental).\\n\\n"
                            + prompt
                        ),
                        "images": [checkout_image, checkin_image],
                    }
                ],
                "stream": False,
                "options": {
                    "temperature": 0.1,
                    "num_predict": 200,
                },
            },
            timeout=180,
        )

        response.raise_for_status()

        ollama_data = response.json()
        message = ollama_data.get("message") or {}

        result = (message.get("content") or "").strip()

        if not result:
            result = (
                "Classification: MANUAL_INSPECTION_REQUIRED\\n"
                "Reason: AI could not provide a complete comparison. "
                "Please inspect both photos manually.\\n"
                "Location: Not determined."
            )

    except requests.exceptions.Timeout:
        frappe.throw("AI comparison timed out. Please try again.")

    except requests.exceptions.RequestException as error:
        frappe.log_error(
            title="Ollama Connection Error",
            message=str(error),
        )
        frappe.throw("Could not connect to the local AI service.")

    except (KeyError, ValueError) as error:
        frappe.log_error(
            title="Ollama Response Error",
            message=str(error),
        )
        frappe.throw("AI returned an invalid response.")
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
