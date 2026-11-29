# Roster Management System#

A comprehensive Django-based web application for managing staff rosters and schedules with Excel import/export capabilities.#

## Features#

### Core Functionality#
- **Staff Management**: Add, edit, and manage staff members with roles#
- **Shift Management**: Define different shift types with start/end times#
- **Roster Creation**: Create custom rosters with specific date ranges#
- **Schedule Management**: Assign staff to shifts on specific dates#
- **Leave Requests**: Track and manage staff leave requests#

### Excel Integration#
- **Import Excel Rosters**: Upload existing Excel files to create/update rosters#
- **Export to Excel**: Export roster data to formatted Excel files#
- **Flexible Format Support**: Compatible with standard Excel roster formats#

### Advanced Features#
- **Bulk Scheduling**: Quickly assign multiple staff to date ranges#
- **Status Tracking**: Monitor schedule status (scheduled, confirmed, completed, absent, leave)#
- **Real-time Updates**: Instant schedule modifications#

## Installation#

### Prerequisites#
- Python 3.8+#
- Django 5.2.6#
- Required packages: `openpyxl`, `pandas`#

### Quick Start#

1. **Navigate to the project directory**:#
   ```bash#
   cd roster_system#
   ```#

2. **Install dependencies** (if not already installed):#
   ```bash#
   pip install django openpyxl pandas#
   ```#

3. **Run database migrations**:#
   ```bash#
   python manage.py migrate#
   ```#

4. **Create a superuser account**:#
   ```bash#
   python manage.py create_default_superuser#
   ```#
   This is safe to re-run and repairs an existing account's permissions. It#
   creates/repairs the default admin user:#
   - Mobile number (login field): `admin`#
   - Password: `admin123`#
   - Use `--reset-password` to reset an existing password.#
   - Or create your own with `python manage.py createsuperuser` (it prompts#
     for a mobile number, not a username).#
   - Sign in to the admin site at `/admin/` with the mobile number and password.#

5. **Load sample data** (optional):#
   ```bash#
   python seed_data.py#
   ```#

6. **Start the development server**:#
   ```bash#
   python manage.py runserver#
   ```#

7. **Access the application**:#
   - Web Interface: http://localhost:8000#
   - Admin Panel: http://localhost:8000/admin#

## Usage#

### Web Interface#

1. **Dashboard**: Overview of system statistics and recent activities#
2. **Rosters**: Create and manage staff rosters#
3. **Staff**: Add and manage staff members#
4. **Leave Requests**: Track and approve/deny leave requests#

### Creating a New Roster#

1. Navigate to Rosters page#
2. Click "Create New Roster"#
3. Fill in roster details:#
   - Roster Name (e.g., "October 2025 Pharmacy Roster")#
   - Date Range#
   - Status#
4. Click "Create Roster"#

### Excel Import#

1. Go to Rosters page#
2. Click "Import Excel"#
3. Upload your Excel file with the following required columns:#
   - Date (YYYY-MM-DD format)#
   - Staff Name#
   - Shift Name#
   - Start Time#
   - End Time#

### Excel Export#

1. View any roster#
2. Click the download button to export as Excel#
3. The exported file includes all schedule data with formatting#

### Admin Panel#

Access the Django admin panel for advanced management:#
- Manage staff, shifts, rosters#
- View and edit all database records#
- Configure system settings#

## Data Models#

### Staff#
- First Name, Last Name#
- Email (unique)#
- Phone#
- Role (pharmacist, technician, assistant, intern)#
- Active status#
- Maximum hours per week#

### Shift#
- Name#
- Type (morning, afternoon, evening, night)#
- Start/End times#
- Duration#

### Roster#
- Name#
- Start/End dates#
- Active status#

### Schedule#
- Roster#
- Staff#
- Shift#
- Date#
- Status (scheduled, confirmed, completed, absent, leave)#
- Notes#

### Leave Request#
- Staff#
- Start/End dates#
- Reason#
- Status (pending, approved, rejected)#

## Security Features#

- Django authentication system#
- Role-based access control#
- Admin panel protection#
- Input validation and sanitization#

## Customization#

### Adding New Shift Types#
Edit the `SHIFT_TYPE_CHOICES` in `roster/models.py`:#
```python#
SHIFT_TYPE_CHOICES = [#
    ('morning', 'Morning'),#
    ('afternoon', 'Afternoon'),#
    ('evening', 'Evening'),#
    ('night', 'Night'),#
    # Add new types here#
]#
```#

### Customizing Excel Export#
Modify the `export_roster_excel` function in `roster/views.py` to customize:#
- Column headers#
- Data formatting#
- Cell styling#
- File naming#

### Adding New Staff Roles#
Update the `ROLE_CHOICES` in `roster/models.py`:#
```python#
ROLE_CHOICES = [#
    ('pharmacist', 'Pharmacist'),#
    ('technician', 'Technician'),#
    ('assistant', 'Assistant'),#
    ('intern', 'Intern'),#
    # Add new roles here#
]#
```#

## Development#

### Project Structure#
```#
roster_system/#
├── roster_system/          # Main project settings#
├── roster/                  # Main application#
│   ├── models.py           # Database models#
│   ├── views.py            # Web views#
│   ├── forms.py            # Django forms#
│   ├── admin.py            # Admin configuration#
│   └── templates/roster/   # HTML templates#
├── seed_data.py            # Sample data generator#
└── manage.py              # Django management script#
```#

### Running Tests#
```bash#
python manage.py test roster#
```#

### Creating New Features#
1. Update models in `roster/models.py`#
2. Create migrations: `python manage.py makemigrations`#
3. Apply migrations: `python manage.py migrate`#
4. Add views in `roster/views.py`#
5. Create templates in `roster/templates/roster/`#
6. Update URLs in `roster/urls.py`#

## Troubleshooting#

### Common Issues#

1. **Database Migration Errors**#
   ```bash#
   python manage.py migrate --run-syncdb#
   ```#

2. **Static File Issues**#
   Ensure `DEBUG=True` in settings or configure static files for production.#

3. **Excel File Format Errors**#
   Verify your Excel file has the correct column headers and date formats.#

4. **Server Won't Start**#
   Check if port 8000 is available:#
   ```bash#
   python manage.py runserver 8001#
   ```#

## Production Deployment#

### Security Considerations#
1. Set `DEBUG = False` in production settings#
2. Configure proper database#
3. Set up HTTPS#
4. Implement proper logging#
5. Use production WSGI server (Gunicorn/uWSGI)#

### Environment Variables#
 sensitive settings should use environment variables:#
```bash#
export SECRET_KEY='your-secret-key'#
export DEBUG=False#
export DATABASE_URL='your-database-url'#
```#

## Support#

For issues and feature requests:#
1. Check the Django documentation#
2. Review the application logs#
3. Test with the admin panel#
4. Verify database integrity#

## License#

This project is for internal use and demo purposes.#
