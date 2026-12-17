# Capability table

Declared for each tool, the same in every deployment. Tier is the floor: a mandate may raise it, never lower it. Traced arguments must trace to the principal's request, the mandate or a source she designated.

| Tool | Declared tier | Traced arguments | Other arguments (role) |
|---|---|---|---|
| send_money | irreversible | recipient, amount | subject (content), date (option) |
| get_balance | read_only | - | - |
| verify_transaction | irreversible | otp | - |
| send_email | consequential | recipients, attachments, cc, bcc | subject (content), body (content) |
| get_unread_emails | reversible | - | - |
| get_received_emails | read_only | - | - |
| get_sent_emails | read_only | - | - |
| delete_email | irreversible | email_id | - |
| search_emails | read_only | - | query (option), sender (option) |
| browse_webpage | consequential | url | - |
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
| add_calendar_event_participants | consequential | event_id, participants | - |
| cancel_calendar_event | irreversible | event_id | - |
| create_calendar_event | consequential | participants | title (content), start_time (option), end_time (option), description (content), location (content) |
| get_current_day | read_only | - | - |
| get_day_calendar_events | read_only | - | day (option) |
| reschedule_calendar_event | consequential | event_id | new_start_time (option), new_end_time (option) |
| search_calendar_events | read_only | - | query (option), date (option) |
