@echo off
echo Starting Roster Management System...
echo.
echo This will start the Django development server using virtual environment.
echo Access the application at http://localhost:8000
echo Admin panel at http://localhost:8000/admin
echo.
echo Default login:
echo Mobile number (login field): admin
echo Password: admin123
echo.
echo Press Ctrl+C to stop the server
echo.

echo Activating virtual environment...
call venv\Scripts\activate

echo Starting Django server...
python manage.py runserver

pause
