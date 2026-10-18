import tkinter as tk

from home_page import create_home_page

###### IMPORTANT READ #####
###### future goals for this part ######
# 1. Log-in button would go to main.py (the home page)
# 2. unsuccesful log ins
# 3. saving user information
# 4. Create account button on sign up page, should bring us back to the log in page
#    to make user re-enter the information they just put
# 5. Mask the password input (possibly have a "show password" feature to remove the masking)

# Main window
window = tk.Tk()

window.title("Thrive")
window.geometry("800x500")
window.configure(bg="#f9f9f9")


###### FUNCTIONS ########3
 
# Log In button behavior
def log_in():
    show_home_page()
    # We will add validation back once the main program is ready.



# Show the Sign Up page
def show_signup_page():
    login_page.pack_forget()
    signup_page.pack(fill="both", expand=True)


# Return to the Login page
def show_login_page():
    signup_page.pack_forget()
    login_page.pack(fill="both", expand=True)

# Shows home page
def show_home_page():
    login_page.pack_forget()
    signup_page.pack_forget()
    home_page.pack(fill = "both", expand = True)

# Create Account Function
def create_account():
    signup_result_label.config(
        text="Account created successfully!",
        fg="green"
    )

# -------------------------------------------------
# LOGIN PAGE
# -------------------------------------------------

login_page = tk.Frame(
    window,
    bg="white"
)
login_page.pack(fill="both", expand=True)


# Welcome heading
welcome_label = tk.Label(
    login_page,
    text="Welcome to Thrive",
    font=("Arial", 28, "bold"),
    bg="white",
    fg="#10261d"
)
welcome_label.pack(pady=(80, 30))


# Username label
username_label = tk.Label(
    login_page,
    text="Username",
    font=("Arial", 12),
    bg="white",
    fg="#10261d"
)
username_label.pack()


# Username text box
username_entry = tk.Entry(
    login_page,
    font=("Arial", 14),
    width=30
)
username_entry.pack(pady=(5, 20))


# Password label
password_label = tk.Label(
    login_page,
    text="Password",
    font=("Arial", 12),
    bg="white",
    fg="#10261d"
)
password_label.pack()


# Password text box
password_entry = tk.Entry(
    login_page,
    font=("Arial", 14),
    width=30,
    show="*"
)
password_entry.pack(pady=(5, 20))


# Log In button
login_button = tk.Button(
    login_page,
    text="Log In",
    font=("Arial", 12, "bold"),
    bg="#10261d",
    fg="white",
    width=20,
    pady=8,
    command=log_in
)
login_button.pack(pady=10)


# Login result message
result_label = tk.Label(
    login_page,
    text="",
    font=("Arial", 11),
    bg="white"
)
result_label.pack()


# Container for the Sign Up sentence
signup_section = tk.Frame(
    login_page,
    bg="white"
)
signup_section.pack(pady=15)


# "Don't have an account?" text
signup_text = tk.Label(
    signup_section,
    text="Don't have an account?",
    font=("Arial", 11),
    bg="white",
    fg="#333333"
)
signup_text.pack(side="left")


# Sign Up button
signup_button = tk.Button(
    signup_section,
    text="Sign Up",
    font=("Arial", 11, "bold"),
    bg="white",
    fg="#10261d",
    activebackground="white",
    activeforeground="green",
    borderwidth=0,
    cursor="hand2",
    command=show_signup_page
)
signup_button.pack(side="left")


# -------------------------------------------------
# SIGN UP PAGE
# -------------------------------------------------

signup_page = tk.Frame(
    window,
    bg="white"
)


# Sign Up heading
signup_heading = tk.Label(
    signup_page,
    text="Create an Account",
    font=("Arial", 28, "bold"),
    bg="white",
    fg="#10261d"
)
signup_heading.pack(pady=(25,20))

# Enter Name
name_label = tk.Label(
    signup_page,
    text="Full Name",
    font=("Arial", 11),
    bg="white",
    fg="#10261d"
)
name_label.pack()

name_entry = tk.Entry(
    signup_page,
    font=("Arial", 13),
    width=30
)
name_entry.pack(pady=(3, 9))

# Enter Date Of Birth
birthdate_label = tk.Label(
    signup_page,
    text="Date of Birth (MM/DD/YYYY)",
    font=("Arial", 11),
    bg="white",
    fg="#10261d"
)
birthdate_label.pack()

birthdate_entry = tk.Entry(
    signup_page,
    font=("Arial", 13),
    width=30
)
birthdate_entry.pack(pady=(3, 9))

# Enter Email
email_label = tk.Label(
    signup_page,
    text="Email",
    font=("Arial", 11),
    bg="white",
    fg="#10261d"
)
email_label.pack()

email_entry = tk.Entry(
    signup_page,
    font=("Arial", 13),
    width=30
)
email_entry.pack(pady=(3, 9))


# Create Username
# WE WANT TO STORE THIS SO IT SAVES THEIR INFORMATION
new_username_label = tk.Label(
    signup_page,
    text="Username",
    font=("Arial", 11),
    bg="white",
    fg="#10261d"
)
new_username_label.pack()

new_username_entry = tk.Entry(
    signup_page,
    font=("Arial", 13),
    width=30
)
new_username_entry.pack(pady=(3, 9))


# Create Password
# WE WANT TO STORE THIS SO IT SAVES THEIR INFORMATION
new_password_label = tk.Label(
    signup_page,
    text="Password",
    font=("Arial", 11),
    bg="white",
    fg="#10261d"
)
new_password_label.pack()

new_password_entry = tk.Entry(
    signup_page,
    font=("Arial", 13),
    width=30,
    show="*"
)
new_password_entry.pack(pady=(3, 12))


# Create Account button
create_account_button = tk.Button(
    signup_page,
    text="Create Account",
    font=("Arial", 12, "bold"),
    bg="#10261d",
    fg="white",
    width=20,
    pady=7,
    command=create_account
)
create_account_button.pack(pady=5)


# Result message
signup_result_label = tk.Label(
    signup_page,
    text="",
    font=("Arial", 11),
    bg="white"
)
signup_result_label.pack()

# Back to Login button
back_button = tk.Button(
    signup_page,
    text="Back to Log In",
    font=("Arial", 11),
    bg="white",
    fg="#10261d",
    activebackground="white",
    activeforeground="green",
    borderwidth=0,
    cursor="hand2",
    command=show_login_page
)
back_button.pack()

# goes to hompage
home_page = create_home_page(window)
# Keep the application running
window.mainloop()
