# 06. File and image management (offline-safe)

## Local store [REC]
- Root: per-user data dir (`platformdirs.user_data_dir`) / `files/`; content-addressed or UUID names: `files/ab/abcd...uuid.webp`. Never use the user's original filename as the storage key (collisions, unsafe characters); keep it as metadata.
- Table `file_object(id UUID, owner_entity, owner_id, kind, local_path, remote_path, sha256, bytes, width, height, mime, original_name, created_at, sync_state, deleted_at)`.

## Processing
- Pillow: open, apply EXIF orientation, resize to a max dimension (e.g. 1600 px), strip unneeded metadata (privacy: GPS), save WebP. Pillow WebP options: `quality` 0–100 (default 80), `method` 0–6 (default 4), `lossless`, `exact`, `exif`, `icc_profile` [DOC D23]. Generate a thumbnail (e.g. 256 px) for lists.
- Compute SHA-256 of the final bytes; store it; verify after download and before upload.
- Do processing in a worker thread (02).

## Consistency between a record and its image (offline) [REC]
1. Write the processed file to a temp path in the same directory, `fsync`, then atomic rename to its final path.
2. In one SQLite transaction: insert `file_object` (sync_state pending) linked to the business record + outbox op for the record (which references `file_id`) + `file_queue` entry.
3. If the app crashes after step 1 but before step 2: an orphan file exists without a row → cleaned by the orphan sweeper.
4. Upload worker: upload to `remote_path = <company>/<entity>/<file_id>.webp` (new path per version, avoids CDN staleness [DOC D14]); mark uploaded with remote checksum; only then is the record op allowed to sync (or the record syncs with `file_id` and the server accepts a pending file state). Choose one ordering and keep it.
5. Download on other devices lazily when first displayed; verify hash.

## Upload queue and failures
`file_queue(file_id, status pending|uploading|done|failed, attempts, next_attempt_at, last_error)`; exponential backoff with jitter [DOC D25]; standard upload ≤ 6 MB, resumable uploads for larger files [DOC D14]; an existing path returns "resource already exists" unless upsert — treat that as success if the hash matches (idempotent re-upload) [REC].

## Orphan cleanup
Periodic job: files on disk without rows (older than 1 day) → delete; rows with `deleted_at` and synced → delete local file after retention; remote orphans cleaned by a server job comparing `storage.objects` with `file_object`.

## Large files
Stream in chunks; never read whole files on the GUI thread; show progress; cap size per kind (e.g. 10 MB before processing).
