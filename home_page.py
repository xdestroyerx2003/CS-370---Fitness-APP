import tkinter as tk


def create_home_page(window):
    # Create the Home page frame
    home_page = tk.Frame(
        window,
        bg="white"
    )

    # Create the heading
    home_heading = tk.Label(
        home_page,
        text="Welcome to Thrive!",
        font=("Arial", 28, "bold"),
        bg="white",
        fg="#10261d"
    )
    home_heading.pack(pady=(80, 20))

    # Create a temporary description
    home_description = tk.Label(
        home_page,
        text="Your fitness dashboard will go here.",
        font=("Arial", 14),
        bg="white",
        fg="#333333"
    )
    home_description.pack()

    # Send the completed frame back to starting_page.py
    return home_page
