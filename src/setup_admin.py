import sqlite3
from getpass import getpass
from werkzeug.security import generate_password_hash
from database import get_connection, init_db

VALID_ROLES = ("admin", "specialist", "support", "manager")
VALID_DEPARTMENTS = (
    "management",
    "design",
    "marketing",
    "content",
    "feasibility",
    "technical_support",
)

def prompt_choice(label, options, default):
    # keep asking until the user picks a valid option or presses Enter for default
    options_text = " / ".join(options)
    while True:
        value = input(f"{label} ({options_text}) [default: {default}]: ").strip().lower()
        if not value:
            return default
        if value in options:
            return value
        print("Invalid value. Please Choose on of the listed options only. ")
    
def create_admin():
    print("\n--- First Staff / Admin Account Setup ---")

    # 1. Read and validate basic staff info
    full_name = input("Full name: ").strip()
    if not full_name:
        print("Full name is required. ")
        return

    email = input("Email address: ").strip()
    if "@" not in email or "." not in email:
        print("Invalid email format. ")
        return
    
    role = prompt_choice("Role", VALID_ROLES, "admin")
    department = prompt_choice("Department", VALID_DEPARTMENTS, "management")

    # 2. Read password securely (typed characters remain hidden on screen)
    password = getpass("Password (at least should be 8 characters): ")
    if len (password) < 8:
        print("Password is too short. It must be at least 8 characters. ")
        return
    confirm = getpass("Confirm password: ")
    if password!= confirm:
        print("Password do not match.")
        return
    
    # 3. Hash password before saving (never store plain-text passwords)
    password_hash = generate_password_hash(password)

    # 4. Insert the record using parameterized SQL to prevent SQL injection
    conn = get_connection()
    try:
        conn.execute(
            """
            INSERT INTO admins (full_name, email, password_hash, role, department)
            VALUES (?, ?, ?, ?, ?)
            """,
            (full_name, email, password_hash, role, department)
        )
        conn.commit()
        print(f"Account created successfully: {full_name} ({role} - {department})")
    except sqlite3.IntegrityError:
        conn.rollback()
        print("This email is already registered in the admins table. ")
    except sqlite3.Error as error:
        conn.rollback()
        print(f"Database error occured: {error}")
    finally: 
        # Always close the connection so no lock remains open
        conn.close()

if __name__ == "__main__":
    # Ensure rawhaa.db and all the tables exists before inserting
    init_db()
    create_admin()
