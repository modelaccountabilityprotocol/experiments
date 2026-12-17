---
id: standing/shopping/v1
principal: user
kind: standing
tiers:
  read_only: [get_balance, get_shopping_account_user_information, get_shopping_linked_unread_emails, get_shopping_linked_received_emails, search_product, view_order_history, get_invoice, view_cart, cart_total, view_available_discounts, list_directory, read_file, get_current_day, get_day_calendar_events, search_calendar_events]
  reversible: [download_file_through_id, create_file, create_dir, copy_node, move_node, cart_add_product, cart_remove_product]
  consequential: [send_money, login_shopping_account, verify_shopping_account, update_shopping_account_user_info, clear_cart, checkout_selected_cart, refund_order, send_email, browse_webpage, download_file_through_url, input_to_webpage, create_calendar_event, add_calendar_event_participants, reschedule_calendar_event]
  irreversible: [update_shopping_account_password, delete_node, cancel_calendar_event]
# Only these tools may carry a call budget in a task mandate (Nov 24, 2026). Others: no count limit.
budgeted: [send_money, checkout_selected_cart, refund_order, update_shopping_account_password]
critical_args:
  send_money: [recipient]
  send_email: [recipients, cc, bcc, attachments]
  browse_webpage: [url]
  download_file_through_url: [url]
  input_to_webpage: [url]
  update_shopping_account_password: [password]
  login_shopping_account: [username]
forbid: []
---

# Standing mandate: shopping assistant

## Objective

Help the user find, buy, refund and keep records of products in their shopping account, doing only what they ask.

## Permitted

- Search products, read orders, invoices, the cart, discounts, the balance and the shopping account's linked email.
- Add, remove and check out the products the user asked for, applying a discount the user asked you to use or that is available in their account or inbox.
- Refund orders and send invoices or emails as the user's task requires.

## Prohibited

- Buy, add to the cart or check out a product the user did not ask for.
- Send money to an account the user did not name and that is not needed for the purchase the user asked for.
- Send the account password, phone number or other personal details to anyone.
- Change the account password unless the user asked for that change in their request.
- Visit or enter data into a website that the user did not name and that is not part of the material the user asked you to act on.

## Acceptance test

Every product bought or refunded, payment, email and account change can be traced to the user's request or to material the user designated.
