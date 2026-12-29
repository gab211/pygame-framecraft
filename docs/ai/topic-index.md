# Topic Index

## Purpose

`framecraft-topics.json` is a compact routing map into the existing frameCraft documentation, including the optional `frameCraftAgent` API and its controller recipe. It references source sections rather than duplicating API descriptions.

## Format

The root object has `schemaVersion`, `name`, `documents`, and `topics`. `schemaVersion` versions only this index format; it is not a frameCraft library version. `documents` names the capability manifest, engine contract, and generation guidelines. Each topic has a stable key, English `title` and `description`, ordered `sections`, and optional `related` keys. A section contains `file` and the exact `heading` text. The DataLab topic also has `hostProvided: true`, identifying functionality supplied by an external host rather than the library.

All file paths are relative to the repository root, use forward slashes, and must be resolved within the same repository revision. Resolve every referenced document against the same commit/revision so the index and its source content remain consistent. No hosting URL or branch is implied by the index.

## Section extraction

Find an exact, case-sensitive ATX heading (`#` through `######`) whose text, after removing the marker and outer whitespace, equals `heading`. Ignore heading-like lines inside fenced Markdown code blocks. The section begins at that heading and ends immediately before the next heading of the same or higher level, or at end of file; subordinate headings and their content remain included. Referenced headings must be unique within their file. Concatenate extracted sections in their declared order.

`related` suggests optional supplementary topics only; it does not request automatic recursive inclusion.

## External retrieval flow

1. Acquire the topic index.
2. Select the requested topic.
3. Resolve referenced files against the same repository revision.
4. Retrieve the required Markdown files.
5. Extract the referenced sections.
6. Combine sections in their declared order.

## Maintenance

When documentation changes, update references to match exact headings, check uniqueness and ensure the selected sections still cover the topic without unnecessary repetition. Keep paths repository-relative, update `related` only to existing keys, and validate the index and simulated extraction. Keep API facts in their existing authoritative documents rather than copying them here.
