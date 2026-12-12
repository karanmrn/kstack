---
name: pr-proof-images
description: Use when a visible change needs before and after images in the PR body or a GitHub image upload fails.
---

# PR proof images

Keep proof on GitHub and out of the repository. Use the project's verification skill to drive the app if available.

## 1. Capture

1. Reproduce the problem on the unfixed build first. A fix without a before image or a before number is not proven.
2. Serve each build on its own private port. Use a production build when the project has one. A dev server can differ.
3. Capture every state the change touches: each changed width, light and dark theme, and one large-text view. Set the theme through the app's stored preference, not the clock.
4. Capture the user action and the state after it. The final screen alone is not proof.
5. Measure what the eye judges. Read computed colours, sizes or counts and put the numbers next to the image.
6. Name files `<before|after>-<feature>-<theme>-<width>[-large].png`. Keep them outside the repository or in a gitignored folder.

Use a browser the machine already has. Never download a browser only to take proof. With Playwright, `channel: "chrome"` drives installed Google Chrome.

## 2. Attach the proof

Publish only when authorised. Open a draft for visible changes. Keep it in draft until all proof images load.

1. Read the full body with `gh-axi pr view "$number" --full`. Preserve unrelated text and existing hosted images.
2. Save the updated Markdown beside the proof files. In **Verification**, pair before and after images with their measurements. Use one relative reference per missing image. Describe the state, width and theme in the alt text, as in `![Before menu, 390px, dark](./before.png)`. List any missing states and why.
3. Check `gh-axi pr edit --help` for `--attach`. If supported, pass one `--attach` per missing file. This example attaches a new pair.

   ```sh
   gh-axi pr edit "$number" --body-file "$body" --attach "$before" --attach "$after"
   ```

4. Read the saved body after every edit, even on error. Keep the prepared body, including its measurements and relative references. Merge unrelated remote edits and any hosted links into it without duplicating proof. Retry only attachments that still lack hosted links.

## 3. Browser fallback

Use a signed-in browser only if the CLI cannot attach the remaining files. Ask for sign-in only if necessary. Never request credentials in chat.

1. Inspect the current comment editor and its upload control on the PR page. Never edit, clear or submit an existing draft. If the editor contains anything, use another empty editor or stop.
2. Attach only the missing files. Wait for a GitHub attachment link per file. Copy only those links. Remove only the markup this upload created. Never submit the comment.
3. Merge unrelated GitHub changes into the prepared body. Replace the corresponding relative references with the hosted links without duplicating proof. Run `gh-axi pr edit "$number" --body-file "$body"`. Apply step 4 above after every edit, even on error.

## 4. Check the result

Reload the PR page. Check that the body preserves unrelated text and shows each intended image exactly once. Each must have `complete === true` and `naturalWidth > 0`. Keep the PR in draft if any check fails. For motion, also attach a recording and check playback.

Never commit screenshots, proof sheets or recordings. Stop only the servers you started, by PID.
