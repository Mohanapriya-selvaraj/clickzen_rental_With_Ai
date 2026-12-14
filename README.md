# ClickZen – ERPNext Customizations and AI-Based Evaluation

## About the Project

ClickZen is a photography equipment sales and rental management system developed using **Frappe Framework and ERPNext v16**.

The project extends standard ERPNext functionality with custom rental management, an online product-selling website, automated notifications, QR-based booking identification, and AI-based equipment quality evaluation.

## 1. Customizations to Standard ERPNext

### Item Customization
Custom fields are added to the standard Item DocType:

- **Allow Rental:** Identifies whether an item is available for rental.
- **Rent Per Day:** Defines the daily rental price.

Server-side validations ensure that rental-enabled items have a valid rental price.

### Serial No Customization

A custom rental status field is added to the standard Serial No DocType.

- Tracks individual equipment availability.
- Maintains rental status.
- Supports equipment allocation and return operations.

### Frappe Hooks and Validations

Server-side validations and Frappe document events are implemented to:

- Validate rental eligibility.
- Check Serial Number availability.
- Prevent conflicting rental reservations.
- Maintain equipment status throughout rental operations.

## 2. Custom Rental Management Module

A dedicated application named **ClickZen Rental** is developed using the Frappe Framework.

### Custom DocTypes

The application contains three custom DocTypes.

**1. Rental Booking**

The main DocType for managing customer rental bookings.

- Customer selection.
- Rental start and end dates.
- Rental item details.
- Serial Number allocation.
- Rental duration and amount calculation.
- Security deposit management.
- Checkout and check-in information.
- Overdue and damage charge calculations.
- Rental status tracking.

**2. Rental Booking Item**

A Child Table DocType used to manage multiple rental items within a booking.

- Item selection.
- Serial Number selection.
- Daily rental price.
- Rental item details.

**3. Rental Settings**

A Single DocType used to configure rental business rules.

- Rental Warehouse.
- Rental Price List.
- Minimum Rental Days.
- Grace Period.
- Overdue Charge Type.
- Overdue Charges.
- Security Deposit Requirements.
- Default Security Deposit.

### Checkout and Check-in Dialog Boxes

Custom dialog boxes are implemented within the Rental Booking form.

**Checkout:**
- Records equipment condition before rental.
- Captures checkout details.
- Updates equipment rental status.

**Check-in:**
- Records returned equipment condition.
- Captures return details.
- Calculates overdue charges.
- Calculates applicable damage charges.
- Updates booking and equipment status.

### Rental Status Management

Manages the rental lifecycle and Serial Number availability.

**Rental Booking:**

`Draft → Submitted → Checked Out → Payment Pending → Completed`

**Serial Number:**

`Available → Reserved → Checked Out → Available`

## 3. AI-Based Equipment Quality Check

An AI-powered equipment damage evaluation feature is developed to compare equipment condition before and after rental.

The feature uses a local Vision Language Model through Ollama.

### Features

- Captures equipment images before rental.
- Captures equipment images after return.
- Compares both images using AI.
- Identifies possible visible scratches, dents, cracks, and physical damage.
- Generates an AI-assisted equipment condition assessment.
- Helps rental staff evaluate equipment condition during check-in.

### AI Workflow

`Before-Rental Image → After-Rental Image → AI Image Comparison → Damage Assessment`

### AI Technology

- **Ollama:** Local AI model execution.
- **Qwen2.5-VL (3B):** Vision Language Model for image analysis.
- **Python:** Backend integration and image processing.

AI-generated assessments assist staff and do not replace manual equipment inspection.

## 4. Online Product-Selling Website

A customer-facing website is developed to display and sell photography equipment.

### Features

- Product listing.
- Product details and images.
- Product pricing.
- Shopping cart.
- Checkout interface.
- Integration with ERPNext product information.

## 5. QR-Based Rental Booking Scanner

A QR-based booking identification feature helps staff retrieve rental booking information.

### Features

- QR code scanning for rental bookings.
- Identification of the corresponding booking.
- Retrieval of booking information.
- Support for rental checkout and check-in operations.

### Rental Notifications

Automated notifications are implemented to keep customers informed about their bookings.

- Rental booking notifications.
- Upcoming rental due-date reminders.
- Customer return reminders.
- Rental status-related notifications.

## 6. Rental Booking Slip Print Format

A custom print format is developed to generate printable rental booking slips.

The booking slip includes:

- Rental Booking ID.
- Customer details.
- Rental period.
- Rental equipment details.
- Serial Numbers.
- Daily rental price.
- Total rental amount.
- Security deposit.
- Booking information.

## 7. Background Jobs and Automation

Frappe background jobs and scheduled tasks are used for automated rental operations.

- Sending rental reminder notifications.
- Processing scheduled rental status updates.
- Handling rental-related background operations.
- Automating customer notifications.

## 8. Overdue Booking Script Report

A custom Script Report named **Overdue Booking** is developed to identify and monitor overdue rental bookings.

The report provides:

- Rental Booking details.
- Customer information.
- Rental due dates.
- Overdue booking information.
- Applicable overdue charges.

This helps staff monitor unreturned equipment and manage overdue rentals.

## 9. Technology Stack

| Technology | Purpose |
|---|---|
| Frappe Framework | Custom application development |
| ERPNext v16 | Core ERP operations |
| Python | Backend logic and validations |
| JavaScript | Client-side scripting and dialog boxes |
| MariaDB | Database |
| Redis | Caching and background jobs |
| HTML and CSS | Website development |
| Ollama | Local AI model execution |
| Qwen2.5-VL (3B) | AI-based image analysis |

## 10. Project Objective

The objective of ClickZen is to demonstrate how standard ERPNext functionality can be extended using the Frappe Framework to develop business-specific customizations and AI-powered features.

The project demonstrates practical implementation of:

- Custom Fields and DocType customization.
- Frappe Hooks and server-side validations.
- Custom DocTypes and Child Tables.
- JavaScript dialog boxes.
- Rental lifecycle and status management.
- Background Jobs and scheduled tasks.
- QR-based booking identification.
- Custom Print Formats.
- Script Reports.
- Online product-selling website.
- AI-based equipment quality evaluation using Vision Language Models.

---

**Project Name:** ClickZen

**Custom Application:** ClickZen Rental

**Framework:** Frappe Framework

**ERP Platform:** ERPNext v16

**AI Runtime:** Ollama

**AI Model:** Qwen2.5-VL (3B)

**Development Focus:** ERPNext Customization, Rental Management, E-Commerce, Workflow Automation, AI-Based Quality Evaluation, and Reporting.
