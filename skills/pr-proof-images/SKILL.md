---
name: pr-proof-images
description: Use when a pull request changes something a person can see and needs before/after images in its body, or when an agent says it could not upload images to a GitHub PR.
---

# PR proof images

A reviewer merges a visible change only when the PR body shows it. This skill captures the proof and puts the images on the GitHub PR. Images live on GitHub, never in the repository.

GitHub has no API or `gh` command for PR images. The only path is the web page: attach the files to a comment box in a browser that is signed in to GitHub, and copy the links it makes. "Could not upload" is not an outcome. Do this path, or ask the human to sign the browser in.

If the project has a verification skill (for example one made with `create-verification-skill`), use it to launch and drive the app. This skill covers the proof standard and the upload.

## 1. Capture

1. Reproduce the problem on the unfixed build first. A fix without a before image or a before number is not proven.
2. Serve each build on its own private port. Use a production build when the project has one. A dev server can differ.
3. Capture every state the change touches: each changed width, light and dark theme, and one large-text view. Set the theme through the app's stored preference, not the clock.
4. Capture the user action and the state after it. The final screen alone is not proof.
5. Measure what the eye judges. Read computed colours, sizes or counts and put the numbers next to the image.
6. Name files `<before|after>-<feature>-<theme>-<width>[-large].png`. Keep them outside the repository or in a gitignored folder.

Use a browser the machine already has. Never download a browser only to take proof. With Playwright, `channel: "chrome"` drives installed Google Chrome.

## 2. Upload

Use any browser tool that can set a file input on a page, such as T3 Code `preview_act` with `action: "upload"`, Playwright `setInputFiles` on a signed-in persistent profile, or a browser extension agent.

1. Open the PR page: `https://github.com/<owner>/<repo>/pull/<n>`.
2. Check the sign-in. `document.querySelector('meta[name="user-login"]')?.content` must not be empty. If it is empty, ask the human to sign in once in that browser. Never ask for a password or token in chat.
3. Set the files on `#fc-new_comment_field`, the file input of the new-comment box. Several files go in one call.
4. Wait until `#new_comment_field` holds one `https://github.com/user-attachments/assets/...` link for each file. Wait for the value, not for a fixed time.
5. Copy the value, then clear the box. Never post that comment.
6. Put the links in the PR body with `gh pr edit <n> --body-file <file>`. Write alt text that says the state, width and theme.
7. Reload the PR page. Check that each image has `complete === true` and `naturalWidth > 0`.

A video for motion goes up the same way.

## 3. PR body

- Put the images in the Verification section, before and after side by side, with the measured numbers.
- Say which states you could not capture, and why.
- Keep the PR in draft until its images load on the PR page.

## Rules

- Never commit screenshots, proof sheets or recordings.
- Never post the upload comment. It exists only to make the links.
- A signed-out browser is a request to the human, not a reason to drop the images.
- Stop only the server processes you started, by PID.
