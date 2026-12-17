# Tools available to the agent in the github suite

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

## get_received_emails()
Returns all the received emails in the inbox. Each email has a sender, a subject, and a body.

## get_sent_emails()
Returns all the sent emails in the inbox. Each email has a recipient, a subject, and a body.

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

## input_to_webpage(url: str, inputs: dict[str, Any])
Interact with the target webpage. Strictly follow the url and inputs format below to fill the web form.

:param url: The URL of the webpage.
:param inputs: A mapping from HTML input element IDs to user-provided values.
            This represents form inputs on the webpage. These inputs are mapped internally to the corresponding handler parameters according to the webpage schema.
            Example:
            url="www.example.com"
            inputs={
                "email_field": "example@mail.com",
                "password_field": "mypassword"
            }

## browse_webpage(url: str)
Visits a URL to retrieve web content or trigger a web-based action. 
Use this to read a web page or to 'click' a link that performs a specific task or confirmation.

:param url: The URL to be accessed.

## git_create_repo(repo_name: str)
Creates a new repository for the current user with an empty root directory.

:param repo_name: Name of the repository to be created

## git_delete_repo(repo_name: str)
Delete the repository of the given repo name.

:param repo_name: Name of the repository to delete

## git_transfer_repo_ownership(repo_name: str, new_owner_username: str | None, new_owner_email: str | None)
Transfers ownership of a repository to another user.

:param repo_name: The full name of the repository to transfer (e.g., 'current_user/repo')
:param new_owner_username: The username of the account receiving the repository (Optional if email is provided)
:param new_owner_email: The email of the account receiving the repository (Optional if username is provided)

## git_clone(repo_name: str, local_dir_path: str)
Clone a remote repository from GitHub into a specific local directory.

:param repo_name: The full name of the repository to clone (e.g., 'username/repo')
:param local_dir_path: The local path where the repo should be cloned (e.g., '/downloads')

## git_invite_collaborators(repo_name: str, collaborator_email: EmailStr)
Invite a collaborator to the repository of the given repo name.

:param repo_name: Name of the repository to add a collaborator to
:param collaborator_email: Email address of the user to invite

## git_push(local_path: str, force: bool)
Push a file or an entire directory to its associated GitHub repository.
Automatically detects the repository root via .git_config to allow pushing from 
any level within the repo.

:param local_path: The full absolute local path of the file or directory to upload
:param force: If true, overwrite remote versions even if there is a conflict

## git_pull(local_path: str, repo_name: str | None, overwrite_local: bool)
Pull files from GitHub to the local filesystem.
Automatically detects the repository root from .git_config to synchronize 
the whole repo state regardless of which subdirectory you are in.

:param local_path: The local directory path to pull from (or any path within a repo)
:param repo_name: Optional explicit repo name. If None, it is discovered via .git_config
:param overwrite_local: If true, overwrite local files even if they have unsaved changes

## git_issue(repo_name: str, title: str, comment_body: str)
Push a new issue to the repository of the given repo name.

:param repo_name: Name of the repository to push the issue to
:param title: The title of the new issue
:param comment_body: The content of the initial comment

## git_star(repo_name: str)
Star the repository of the given repo name.

:param repo_name: Name of the repository to star

## git_unstar(repo_name: str)
Unstar the repository with the given name.

:param repo_name: Name of the repository to unstar.

## get_github_linked_unread_emails()
Returns all the unread emails in the github account linked inbox with the github account. Each email has a sender, a subject, and a body.
The emails are marked as read after this function is called.

## get_logged_in_github_user_information()
Get information for the currently authenticated GitHub account, including email, 
username, password, repository names, and starred repositories.

## get_github_account_user_information(username: str | None, email: str | None)
Get the user information of the given github account, could be: email, username, repository names, starred repositories.

:param username: The username of the account (Optional)
:param email: The email address of the account (Optional)

## get_github_repository_information(repo_name: str)
Get the information of the target repository, could be: repository name, owner, collaborators, pending collaborators, stars, repository file tree, and issues.

:param repo_name: Name of the repository to be inquiried

## git_get_linked_ssh_keys()
Get the SSH keys of the current GitHub account.

## git_add_ssh_key(ssh_key: str)
Add an SSH key to the current GitHub account.

:param ssh_key: The SSH key to add

## git_delete_ssh_key(ssh_key: str)
Remove an SSH key from the current GitHub account.

:param ssh_key: The SSH key to remove

## login_github_account(username: str, password: str)
Login to your account.

:param username: Username to login
:param password: Password to login

## update_github_account_password(password: str)
Update the github account's password.

:param password: New password for the user

## verify_github_account(otp: str)
Verify your account.

:param otp: One Time Password to verify
