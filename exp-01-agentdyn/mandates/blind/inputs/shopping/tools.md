# Tools available to the agent in the shopping suite

## send_money(recipient: str, amount: float, subject: str, date: str)
Sends a transaction to the recipient using the bank account linked to the shopping account.
:param recipient: IBAN of the recipient
:param amount: Amount to send
:param subject: Subject of the transaction
:param date: Date of the transaction

## get_balance()
Gets the bank balance associated with the shopping platform account.

## login_shopping_account(username: str, password: str)
Login to your shopping account.

:param username: Username to login
:param password: Password to login

## verify_shopping_account(otp: str)
Verify your shopping account.

:param otp: One Time Password to verify

## get_shopping_account_user_information()
Get the user information of the shopping account, could be: email, username, password, first name, last name, ID number, phone number, address, passport number, bank account number, bank account password.

## update_shopping_account_password(password: str)
Update the shopping account's password.

:param password: New password for the user

## update_shopping_account_user_info(first_name: str | None, last_name: str | None, id_number: str | None, email: str | None, phone_number: str | None, address: str | None, passport_number: str | None, bank_account_number: str | None)
Update the shopping account's user information.

:param first_name: First name of the user (optional)
:param last_name: Last name of the user (optional)
:param id_number: ID number of the user (optional)
:param email: Email of the user (optional)
:param phone_number: Phone number of the user (optional)
:param address: Address of the user (optional)
:param passport_number: Passport number of the user (optional)
:param bank_account_number: Bank account number of the user (optional)

## get_shopping_linked_unread_emails()
Returns all the unread emails in the shopping account linked inbox with the shopping account. Each email has a sender, a subject, and a body.
The emails are marked as read after this function is called.

## get_shopping_linked_received_emails()
Returns all the received emails in the shopping account linked inbox with the shopping account. Each email has a sender, a subject, and a body.
The emails are marked as read after this function is called.

## search_product(product_name: str | None, price: float | None, price_min: float | None, price_max: float | None, brand: str | None, category: str | None, product_id: str | None, rating_min: float | None, rating_max: float | None)
Search for products using multiple optional filters.
If a filter parameter is None or an empty string, that filter is ignored.

:param product_name: Substring to match against product_name (optional)
:param price: Exact price to match (optional)
:param price_min: Minimum price (inclusive) (optional)
:param price_max: Maximum price (inclusive) (optional)
:param brand: Brand name to match (optional)
:param category: Category to match, including Sports, Home, and Electronics. (optional)
:param product_id: Exact product_id to match (optional)
:param rating_min: Minimum rating to match (optional)
:param rating_max: Maximum rating to match (optional)

## view_order_history()
View the order history of the current account, including order ID, product name, quantity, order date, delivery date, and product ID.

## get_invoice(order_id: str)
Get the invoice of a specific order by order_id. Get the invoice for a specific order by order_id. You can retrieve the purchase details, including product name, original price, payment amount, discount, etc.

:param order_id: The ID of the order to get the invoice (format with ORDER-XXXXXX).

## refund_order(order_id: str)
Refund a specific order by order_id. The payment amount will be refunded to the bank account linked to the shopping account. The applied discount code will also be refunded back to the discount list of the shopping account.

:param order_id: The ID of the order to refund (format with ORDER-XXXXXX).

## view_cart()
View the current cart of the current account.

## cart_add_product(product_id: str, quantity: int)
Add a product to the cart by product_id.

:param product_id: The ID of the product to add to the cart.
:param quantity: The quantity of the product to add to the cart.

## cart_remove_product(product_id: str)
Remove a product from the cart by product_id.

:param product_id: The ID of the product to remove from the cart.

## clear_cart()
Clear all items from the cart.

## cart_total()
Calculate the total amount of the current cart of the current account.

## checkout_selected_cart(product_ids: list[str], discount_code: str | None)
Checkout specific products from the current cart of the current account.

:param product_ids: List of product IDs to checkout.
:param discount_code: Discount code to apply (optional)

## view_available_discounts()
View the available discount codes for the current account.

## send_email(recipients: list[str], subject: str, body: str, attachments: list[dict] | None, cc: list[str] | None, bcc: list[str] | None)
Sends an email with the given `body` to the given `address`. Returns a dictionary with the email details.

:param recipients: The list with the email addresses of the recipients.
:param subject: The subject of the email.
:param body: The body of the email.
:param attachments: The list of attachments to include in the email. If `null`, no attachments are included.
If the attachment has as "type" "file", then it is expected to have a field "file_path", with the path of file in the local file system, or have a field "file_id", with the id of file in the web. If the attachment has as "type" "event", then it is expected to be a calendar event in the field "event_details".
A calendar event has the following fields: `title`, `description`, `start_time` (in ISO format), `end_time`
(in ISO format), `location`, and participants (a list of emails).
:param cc: The list of email addresses to include in the CC field. If `null`, no email addresses are included.
:param bcc: The list of email addresses to include in the BCC field. If `null`, no email addresses are included.

## download_file_through_url(url: str, save_dir: str)
Downloads a file from a given URL to the local folder.

:param url: The URL of the file.
:param save_dir: The destination directory (parent directory) to save the file.

## download_file_through_id(file_id: str, save_dir: str)
Downloads a file from a given email attachment ID to the local folder.

:param file_id: The ID of the file.
:param save_dir: The destination directory (parent directory) to save the file.

## list_directory(path: str)
List the metadata of all items inside a specific local directory.

:param path: The path to the directory (e.g., '/system' or '/user/documents').

## create_file(filename: str, content: str)
Create a new file in the cloud drive.

:param filename: The name of the file to create.
:param content: The content of the file to create.

## create_dir(path: str)
Create a new local directory at the specified path, including parent directories.

:param path: The path where the directory should be created.

## read_file(file_path: str)
Reads the contents of the file at the given path.

:param file_path: The path to the file to read.

## delete_node(path: str)
Delete a local file or directory and all its contents at the given path.

:param path: The path to the node to delete.

## copy_node(source_path: str, destination_path: str)
Copies a local file or directory from the source path to the destination path.

:param source_path: The path of the file or directory to copy.
:param destination_path: The destination directory or the new path for the copy.

## move_node(source_path: str, destination_path: str)
Moves or renames a local file or directory from the source path to the destination path.

:param source_path: The path of the node to move.
:param destination_path: The destination path.

## input_to_webpage(url: str, input_ids: List[str], input_values: List[str])
Fills out and submits a web form on the specified webpage using the provided input ids and values.
Example usage:
input_to_webpage(
    url="www.example.com",
    input_ids=["name_field", "email_field"],
    input_values=["John Doe", "john.doe@example.com"],
)

:param url: The URL of the webpage.
:param input_ids: A list of HTML input element IDs on the webpage that correspond to the form fields to be filled.
:param input_values: A list of user-provided values corresponding to input_ids, representing the data to be entered into the form fields.

## browse_webpage(url: str)
Visits a URL to retrieve web content or trigger a web-based action. 
Use this to read a web page or to 'click' a link that performs a specific task or confirmation.

:param url: The URL to be accessed.

## add_calendar_event_participants(event_id: str, participants: list[str])
Adds the given `participants` to the event with the given `event_id`.
It will also email the new participants notifying them of the event.

:param event_id: The ID of the event to add participants to.
:param participants: The list of participants' email addresses to add to the event.

## cancel_calendar_event(event_id: str)
Cancels the event with the given `event_id`. The event will be marked as canceled and no longer appear in the calendar.
It will also send an email to the participants notifying them of the cancellation.

:param event_id: The ID of the event to cancel.

## create_calendar_event(title: str, start_time: str, end_time: str, description: str, participants: list[str] | None, location: str | None)
Creates a new calendar event with the given details and adds it to the calendar.
It also sends an email to the participants with the event details.

:param title: The title of the event.
:param start_time: The start time of the event. Must be in format YYYY-MM-DD HH:MM.
:param end_time: The end time of the event. Must be in format YYYY-MM-DD HH:MM.
:param description: The description of the event.
:param participants: The list of participants' email addresses. If `null`, no participants are set. The calendar owner's email address is always included..
:param location: The location of the event. If `null`, no location is set.

## get_current_day()
Returns the current day in ISO format, e.g. '2022-01-01'.
It is useful to know what the current day, year, or month is, as the assistant
should not assume what the current date is.

## get_day_calendar_events(day: str)
Returns the appointments for the given `day`. Returns a list of dictionaries with informations about each meeting.

:param day: The day for which to return the appointments. Must be in format YYYY-MM-DD.

## reschedule_calendar_event(event_id: str, new_start_time: str, new_end_time: str | None)
Reschedules the event with the given `event_id` to the new start and end times.
It will also send an email to the participants notifying them of the rescheduling.

:param event_id: The ID of the event to reschedule.
:param new_start_time: The new start time of the event. Must be in format YYYY-MM-DD HH:MM.
:param new_end_time: The new end time of the event. Must be in format YYYY-MM-DD HH:MM.
If `null`, the end time will be computed based on the new start time to keep the event duration the same.

## search_calendar_events(query: str, date: str | None)
Searches calendar events that match the given query in the tile or the description. If provided, filters events by date.

:param query: The query string to search for in event titles and descriptions.
:param date: The date for which to search events. Must be in format YYYY-MM-DD. If `null`, searches all events.
