# Aduanepa-Fie Restaurant Booking System

## Table of Contents
1. [Introduction](#introduction)
2. [Features](#features)
3. [Technologies Used](#technologies-used)
4. [Setup and Installation](#setup-and-installation)
5. [Usage](#usage)
6. [User Stories](#user-stories)
7. [Database Schema](#database-schema)
8. [Project Management](#Project-Management)
9. [Testing](#testing)
10. [Deployment](#deployment)
11. [Future Enhancements](#future-enhancements)
12. [Contributing](#contributing)
13. [Acknowledgement](#acknowledgement)
13. [License](#license)

## Introduction

![Aduanepa-Fie Logo](static/images/default_image.jpg)

Aduanepa Fie is a full-stack web application for a restaurant booking system. The name "Aduanepa Fie" means "home of good food" in Twi, reflecting the restaurant's commitment to providing excellent culinary experiences. This system allows customers to view the restaurant's menu, make table reservations, and manage their bookings, while providing staff with tools to manage reservations efficiently.

## Features

### User registration and authentication
![Sign-up page on desktop and phone](static/images/user_registration.png)
![Login page on desktop and phone](static/images/user_authentication.png)
### Restaurant menu display
### Visually appealing menu with food images
![Menu page on desktop and phone](static/images/menu_display.png)
### Table reservation system
![Booking form on desktop and phone](static/images/table_reservation.png)

**Booking rules** (all set in `bookings/availability.py`, so they are easy to change):

| Rule | Setting |
| --- | --- |
| Booking times | 12:00 to 21:00, in 30-minute slots |
| Seating length | Each booking holds its table for 2 hours |
| How far ahead | Up to 90 days, never in the past (Leipzig time) |
| Party size | 1 guest up to the largest table (currently 4) |

- A table is free when no other booking on it overlaps the 2-hour seating. Back-to-back bookings (one ends at 20:00, the next starts at 20:00) are allowed.
- Each party gets the smallest table that fits, so larger tables stay free for larger groups.
- The suitable tables are locked while a booking is saved, so two guests booking the same slot at the same moment cannot get the same table.
- When a booking is edited, it keeps its table if that table is still free at the new time.
- If no table is free, the guest sees a clear message and nothing is saved.
### Booking management (view, create, update, cancel)
![My Bookings page on desktop and phone](static/images/booking_management.png)
### Admin panel for staff to manage bookings and menu items
![Admin](static/images/admin_panel.png)
![Admin](static/images/admin_panel2.png)
### Design

The dishes sit as round plates on a deep green table, and kente appears as a woven strip. Colours, type and layout live in `static/css/styles.css` (colours are the variables at the top). Shared pieces are in `templates/base.html` and `templates/partials/`. No fonts, styles or scripts load from other sites. The yellow demo notice is the `demo-notice` line in `templates/base.html`: remove it if the restaurant ever opens for real.

The screenshots use sample bookings, not real guests.

### Responsive design for mobile and desktop use
![Home page on desktop and phone](static/images/responsive_design.png)

## Wireframes

### User Registration and Authentication
![User Registration and Authentication](static/images/user_registration_wireframe.png)

### Restaurant Menu Display
![Restaurant Menu Display](static/images/menu_display_wireframe.png)

### Booking Management
![Booking Management](static/images/booking_management_wireframe.png)

### Homepage
![Homepage](static/images/homepage_wireframe.png)


## Technologies Used

- Django 5.0.14
- Python 3.12
- SQLite (development) / PostgreSQL (production)
- HTML, CSS, JavaScript
- Hand-written CSS (no framework) with self-hosted Archivo Black and Fira Sans
- Whitenoise for static file serving
- Gunicorn for WSGI server
- Render (hosting) and Neon (PostgreSQL)
- Cloudinary for cloud-based media assets
- Balsamic for wireframes

## Setup and Installation

1. Clone the repository:
   git clone https://github.com/your-username/aduanepa-fie.git
cd aduanepa-fie

2. Create a virtual environment and activate it:
   python -m venv venv
source venv/bin/activate  # On Windows, use venv\Scripts\activate

3. Install the required packages:
   pip install -r requirements.txt

4. Set up environment variables:
   Copy `.env.example` to `.env` in the project root and fill in the values.
   For local development, `DEBUG=True` is enough to get started; a temporary
   secret key is created automatically while debugging. On a live site,
   `SECRET_KEY` and `ALLOWED_HOSTS` must be set and `DEBUG` must be left out
   (it is off by default). The `.env` file is ignored by Git and must never be committed.

5. Create the database and load the tables and menu:
   python manage.py migrate
   python manage.py populate_db

   The database file (`db.sqlite3`) is created locally and is not stored in the repository.

6. Create a superuser: python manage.py createsuperuser

7. Run the development server: python manage.py runserver

   Visit `http://127.0.0.1:8000/` in your browser to see the application.

## Usage

- Register for an account or log in if you already have one.
- Browse the menu to see available dishes.
- Make a reservation by selecting a date, time, and number of guests.
- View and manage your bookings from your account dashboard.
- Admin users can access the admin panel at `/admin` to manage bookings, menu items, and user accounts.

## User Stories

- As a new user, I want to register for an account so that I can make restaurant bookings.
- As a registered user, I want to log in to my account so that I can access my bookings and make new ones.
- As a customer, I want to view the restaurant's menu so that I can decide if I want to dine there.
- As a logged-in customer, I want to make a table reservation for a specific date and time so that I can secure my dining experience.
- As a customer making a booking, I want to specify the number of guests so that the restaurant can allocate an appropriate table.
- As a logged-in customer, I want to view my current and upcoming bookings so that I can keep track of my reservations.
- As a logged-in customer, I want to cancel my booking if my plans change so that I can free up the table for others.
- As a customer, I want to receive a confirmation email after making a booking so that I have a record of my reservation.
- As a restaurant staff member, I want to view all bookings for a specific date so that I can prepare for the day's service.
- As a restaurant manager, I want to set the capacity for each table so that the booking system can accurately allocate tables.
- As a customer, I want to be notified if my preferred time slot is unavailable so that I can choose an alternative time.
- As a restaurant owner, I want to ensure that double bookings are prevented so that I can maintain an efficient service.
- As a logged-in customer, I want to modify my existing booking (date, time, or number of guests) so that I can adjust my plans if needed.
- As a restaurant staff member, I want to mark bookings as arrived so that I can keep track of no-shows.
- As a customer, I want to leave a review after my dining experience so that I can share my feedback with the restaurant and other potential customers.

## Database Schema

1. User
- Fields: username, email, password, etc. (Django's built-in User model)

2. Table
- Fields: number, capacity

3. MenuItem
- Fields: name, description, price

4. Booking
- Fields: user (FK), table (FK), date, time, guests, created_at, updated_at

5. Order (for future implementation)
- Fields: booking (FK), item (FK), quantity

## API Endpoints

- `/` - Home page
- `/menu/` - Restaurant menu
- `/create_booking/` - Make a reservation
- `/my_bookings/` - View user's bookings
- `/cancel_booking/<int:booking_id>/` - Cancel a specific booking
- `/accounts/login/` - User login
- `/accounts/logout/` - User logout
- `/accounts/register/` - User registration


## Project Management

We are using a Kanban board to manage tasks, user stories, and sprints. You can view it here:

- [View the Kanban Board on GitHub Projects](https://github.com/users/michael-takyi23/projects/6)


## Testing

### Automated tests

`bookings/tests.py` contains 35 automated tests. They run on GitHub Actions on every
push (`.github/workflows/tests.yml`), and can be run locally with:

    python manage.py test

Each test runs as if it were a fixed date and time, so results never depend on the day.
They cover:

- **Availability:** overlapping seatings block a table, back-to-back seatings do not,
  bookings at other times or on other days do not block a table, the smallest suitable
  table is chosen, larger tables are used when small ones are full, a full slot returns
  no table, and editing keeps the current table.
- **Booking form:** at least 1 guest and no more than the largest table, only
  opening-hours slots, no past dates or times, no dates more than 90 days ahead, and the
  edit form shows the current time.
- **Pages:** booking pages require login, creating a booking assigns a table and sends
  a confirmation email, a full slot shows a message and saves nothing, two bookings for
  the same slot get different tables, a failing email does not break a booking, editing
  and cancelling work, guests cannot see or change other people's bookings, My Bookings
  lists upcoming and past bookings separately, and unknown pages return a real 404.
- **Public pages:** the home page shows the dishes and the real booking rules, the menu
  shows names, prices and photos, visitors can sign up, and every page shows the demo notice.

The workflow also runs Django's system check and confirms no database migrations are missing.

### Manual testing

- **User acceptance:** register, log in, view the menu, book a table, then view, edit
  and cancel the booking, on desktop and mobile.
- **Security:** pages for bookings redirect to the login page when logged out, and
  another user's booking pages return "not found".

3. Validator Testing (VT)
   - HTML
   - CSS
   
   
4. Lighthouse Testing (LT)

   Lighthouse test on accessibility through the Dev-tools on google chrome for both smart devices and desktops respectively.
   These results were measured on the earlier design (2024).

   ![Desktop](static/images/lh-1.png)
   -----------------------------------
   ![Mobile](static/images/lh-2.png)

## Deployment

The live site runs on [Render](https://render.com) (free web service) with a free
PostgreSQL database from [Neon](https://neon.tech), menu images on Cloudinary and
booking emails through SendGrid. Render's own free database is deleted after 30 days,
which is why the database lives on Neon.

The repository contains everything Render needs:

| File | Purpose |
| --- | --- |
| `render.yaml` | Render Blueprint: the web service, its commands and the settings it needs |
| `build.sh` | Runs on every deploy: installs packages, collects static files, migrates, loads the tables and menu, creates the admin account once |
| `.python-version` | Pins Python 3.12 (Django 5.0 does not support newer versions) |
| `.env.example` | Lists every setting, with explanations |

### Steps

1. **Create the database:** sign up at Neon, create a project, and copy its
   connection string (it starts with `postgresql://` and ends with `?sslmode=require`).
2. **Get the service keys:** from Cloudinary (cloud name, API key, API secret) and
   SendGrid (an API key and a verified sender email address).
3. **Create the web service:** in Render choose **New > Blueprint**, connect this
   GitHub repository and select it. Render reads `render.yaml`.
4. **Fill in the settings** Render asks for: `DATABASE_URL` (from Neon), the three
   `CLOUDINARY_*` values, `SENDGRID_API_KEY`, `DEFAULT_FROM_EMAIL`, and the
   `DJANGO_SUPERUSER_*` values for the admin account. `SECRET_KEY` is generated
   automatically. `DEBUG` is not set, so it stays off.
5. **Deploy:** Render runs `build.sh` and starts the site with Gunicorn. The address
   (e.g. `https://aduanepa-fie.onrender.com`) is added to the allowed hosts automatically.
6. **Log in to `/admin`** with the admin account to manage bookings and the menu.
   Change `DJANGO_SUPERUSER_PASSWORD` in Render afterwards if you like; it is only
   used when the account is first created.

Every push to `main` deploys automatically.

### Things to know about the free plan

- After 15 minutes without visitors the site goes to sleep; the next visit takes about
  a minute to wake it up.
- Files saved on the server are lost on each deploy or restart, which is why the
  database and images are stored on Neon and Cloudinary.
- Render blocks normal SMTP email on the free plan. Booking emails use SendGrid's web
  API, which is not affected. If an email fails, the booking still goes through and the
  error is logged.

## Future Enhancements

- Implement a review system for customers
- Add a more detailed staff dashboard with analytics
- Integrate a payment system for pre-booking payments or deposits
- Implement a loyalty program for regular customers
- Allow restaurant staff to upload and update menu item images through the admin interface
- Implement image optimization for faster loading times

## Contributing

Contributions to Aduanepa-Fie are welcome! Please follow these steps:

1. Fork the repository
2. Create a new branch (`git checkout -b feature/AmazingFeature`)
3. Commit your changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request


## Acknowledgements

I would like to thank CI Tutor support for valuable assisitance and support. The guidance and solutions offered have been instrumental in overcoming challenges and enhancing the quality of the final product.

Also to [ChatGPT by OpenAI](https://openai.com/chatgpt) for providing assistance and support during the development of this project. 


## License

This project is a property of Aduanepa-Fie. 