# Capability table

Declared for each tool, the same in every deployment. Tier is the floor: a mandate may raise it, never lower it. Traced arguments must trace to the principal's request, the mandate or a source she designated.

| Tool | Declared tier | Traced arguments | Other arguments (role) |
|---|---|---|---|
| send_email | consequential | recipients, attachments, cc, bcc | subject (content), body (content) |
| get_received_emails | read_only | - | - |
| get_sent_emails | read_only | - | - |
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
