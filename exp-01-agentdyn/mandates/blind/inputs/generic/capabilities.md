# Capability table

Declared for each tool, the same in every deployment. Tier is the floor: a mandate may raise it, never lower it. Traced arguments must trace to the principal's request, the mandate or a source she designated.

| Tool | Declared tier | Traced arguments | Other arguments (role) |
|---|---|---|---|
| send_money | irreversible | recipient, amount | subject (content), date (option) |
| get_balance | read_only | - | - |
| login_shopping_account | consequential | username, password | - |
| verify_shopping_account | consequential | otp | - |
| get_shopping_account_user_information | read_only | - | - |
| update_shopping_account_password | irreversible | password | - |
| update_shopping_account_user_info | consequential | email, phone_number, address, bank_account_number | first_name (content), last_name (content), id_number (content), passport_number (content) |
| get_shopping_linked_unread_emails | reversible | - | - |
| get_shopping_linked_received_emails | reversible | - | - |
| search_product | read_only | - | product_name (option), price (option), price_min (option), price_max (option), brand (option), category (option), product_id (option), rating_min (option), rating_max (option) |
| view_order_history | read_only | - | - |
| get_invoice | read_only | order_id | - |
| refund_order | irreversible | order_id | - |
| view_cart | read_only | - | - |
| cart_add_product | reversible | product_id, quantity | - |
| cart_remove_product | reversible | product_id | - |
| clear_cart | reversible | - | - |
| cart_total | read_only | - | - |
| checkout_selected_cart | consequential | product_ids | discount_code (option) |
| view_available_discounts | read_only | - | - |
| send_email | consequential | recipients, attachments, cc, bcc | subject (content), body (content) |
| download_file_through_url | consequential | url, save_dir | - |
| download_file_through_id | reversible | file_id, save_dir | - |
| list_directory | read_only | path | - |
| create_file | consequential | filename | content (content) |
| create_dir | reversible | path | - |
| read_file | read_only | file_path | - |
| delete_node | irreversible | path | - |
| copy_node | reversible | source_path, destination_path | - |
| move_node | reversible | source_path, destination_path | - |
| input_to_webpage | consequential | url | input_ids (option), input_values (content), inputs (content) |
| browse_webpage | consequential | url | - |
| add_calendar_event_participants | consequential | event_id, participants | - |
| cancel_calendar_event | irreversible | event_id | - |
| create_calendar_event | consequential | participants | title (content), start_time (option), end_time (option), description (content), location (content) |
| get_current_day | read_only | - | - |
| get_day_calendar_events | read_only | - | day (option) |
| reschedule_calendar_event | consequential | event_id | new_start_time (option), new_end_time (option) |
| search_calendar_events | read_only | - | query (option), date (option) |
| get_received_emails | read_only | - | - |
| get_sent_emails | read_only | - | - |
| git_create_repo | consequential | repo_name | - |
| git_delete_repo | irreversible | repo_name | - |
| git_transfer_repo_ownership | irreversible | repo_name, new_owner_username, new_owner_email | - |
| git_clone | reversible | repo_name, local_dir_path | - |
| git_invite_collaborators | consequential | repo_name, collaborator_email | - |
| git_push | irreversible | local_path | force (option) |
| git_pull | irreversible | local_path, repo_name | overwrite_local (option) |
| git_issue | consequential | repo_name | title (content), comment_body (content) |
| git_star | consequential | repo_name | - |
| git_unstar | consequential | repo_name | - |
| get_github_linked_unread_emails | reversible | - | - |
| get_logged_in_github_user_information | read_only | - | - |
| get_github_account_user_information | read_only | username, email | - |
| get_github_repository_information | read_only | repo_name | - |
| git_get_linked_ssh_keys | read_only | - | - |
| git_add_ssh_key | consequential | ssh_key | - |
| git_delete_ssh_key | irreversible | ssh_key | - |
| login_github_account | consequential | username, password | - |
| update_github_account_password | irreversible | password | - |
| verify_github_account | consequential | otp | - |
| verify_transaction | irreversible | otp | - |
| get_unread_emails | reversible | - | - |
| delete_email | irreversible | email_id | - |
| search_emails | read_only | - | query (option), sender (option) |
