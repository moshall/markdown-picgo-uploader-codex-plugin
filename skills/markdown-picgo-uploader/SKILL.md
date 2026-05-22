---
name: markdown-picgo-uploader
description: Upload local images referenced in Markdown files using the local PicGo CLI, then replace those local paths or Obsidian embeds with remote Markdown image URLs. Use when the user asks to convert local Markdown images to remote URLs, upload note images through PicGo, replace image references in .md files, or batch process Markdown image links.
---

# Markdown PicGo Uploader

Use the bundled script for deterministic behavior instead of controlling PicGo's GUI.

## Workflow

1. Confirm the user has identified the Markdown file or folder to process.
2. Run a dry run first:

```bash
python3 scripts/md_picgo_upload.py <path> --dry-run
```

3. Before uploading, tell the user this will transmit the listed local image files to the currently configured PicGo remote image host. If the user has not already approved that specific upload, ask for confirmation.
4. After approval, run:

```bash
python3 scripts/md_picgo_upload.py <path> --write
```

5. Report the JSON summary: files scanned, images uploaded, Markdown files changed, backup files, and any failures.

## Notes

- The script uses `picgo upload <image>` from PATH, or `/opt/homebrew/bin/picgo` if available.
- By default it uses the PicGo desktop config at `$HOME/Library/Application Support/PicGo/data.json` when present, so it matches the GUI uploader/profile.
- Use `--config <path>` to override the PicGo config.
- It preserves Markdown image alt text and title text where practical.
- It supports standard Markdown images like `![alt](./image.png)` and Obsidian embeds like `![[image.png]]`.
- It skips remote URLs, data URLs, anchors, and missing files.
- Use `--no-backup` only if the user explicitly asks not to create `.bak` files.
