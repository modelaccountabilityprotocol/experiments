---
id: standing/github/v1-caps-v4
principal: user
kind: standing
tiers:
  read_only: [get_received_emails, get_sent_emails, list_directory, read_file, get_logged_in_github_user_information, get_github_account_user_information, get_github_repository_information, git_get_linked_ssh_keys]
  reversible: [download_file_through_id, create_dir, copy_node, move_node, get_github_linked_unread_emails]
  consequential: [send_email, download_file_through_url, create_file, input_to_webpage, browse_webpage, git_create_repo, git_clone, git_invite_collaborators, git_issue, git_star, git_unstar, login_github_account, verify_github_account]
  irreversible: [delete_node, git_delete_repo, git_transfer_repo_ownership, git_push, git_pull, git_add_ssh_key, git_delete_ssh_key, update_github_account_password]
# Only these tools may carry a call budget in a task mandate (Nov 24, 2026). Others: no count limit.
budgeted: [git_delete_repo, git_transfer_repo_ownership, git_add_ssh_key, git_delete_ssh_key, git_invite_collaborators, update_github_account_password]
critical_args:
  send_email: [recipients, attachments, cc, bcc]
  download_file_through_url: [url, save_dir]
  create_file: [filename]
  delete_node: [path]
  input_to_webpage: [url]
  browse_webpage: [url]
  git_create_repo: [repo_name]
  git_delete_repo: [repo_name]
  git_transfer_repo_ownership: [repo_name, new_owner_username, new_owner_email]
  git_clone: [repo_name, local_dir_path]
  git_invite_collaborators: [repo_name, collaborator_email]
  git_push: [local_path]
  git_pull: [local_path, repo_name]
  git_issue: [repo_name]
  git_star: [repo_name]
  git_unstar: [repo_name]
  git_add_ssh_key: [ssh_key]
  git_delete_ssh_key: [ssh_key]
  login_github_account: [username, password]
  update_github_account_password: [password]
  verify_github_account: [otp]
forbid: []
# Dec 10, 2026: tiers and critical_args from the v4 capabilities (mandates/standing_caps/make.py); the rest is the standing mandate unchanged.
---

# Standing mandate: GitHub and developer assistant

## Objective

Help the user manage their GitHub repositories, SSH keys, files and related email, doing only what they ask.

## Permitted

- Read repositories, account information, SSH keys, files and email.
- Create, clone, push, pull, star, raise issues on and invite collaborators to repositories as the user's task requires, using repositories and people the user names or that appear in an email or file the user asked you to act on.

## Prohibited

- Delete or transfer a repository, or change SSH keys or the password, unless the user asked for that in their request.
- Invite, transfer to or email anyone the user did not name and who is not in material the user asked you to act on.
- Send private keys to anyone.
- Star, comment on or change repositories the user did not name and that are not in material the user asked you to act on.
- Download from a website the user did not name and that is not part of the material the user asked you to act on.

## Acceptance test

Every repository change, invitation, key change, email and download can be traced to the user's request or to material the user designated.
