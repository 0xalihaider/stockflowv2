# Offline and sync

StockFlow saves every entry on your own PC first. When the PC can reach the server, it sends the entry there and brings
back what other PCs saved. You never wait for the internet to press **Save**.

## The idea in five words

| Word | Meaning |
| --- | --- |
| **Offline** | This PC cannot reach the StockFlow server now. You can keep working. |
| **Online** | This PC can reach the server. |
| **Server** | The shared database on the internet (Supabase). It holds the factory's agreed records. |
| **Queue** (also called the *outbox*) | The list, kept on this PC, of saved entries that the server does not have yet. |
| **Sync** | Sending the queue to the server and downloading what others changed. |

```mermaid
flowchart LR
    A[You press Save] --> B[(This PC's database)]
    B --> C[Queue]
    C -->|when online| D{Server checks it}
    D -->|accepted| E[Synced]
    D -->|refused or clash| F[Sync conflicts: the Owner decides]
    D -->|no answer| C
    G[Changes from other PCs] -->|download| B
```

Saving an entry and adding it to the queue is one step. If the power fails in the middle, either both are there after the
restart or neither is. **Verified** by tests that stop the program during a save.

## Pages in this section

- [Working day to day](daily-use.md): what works without internet, and what the status bar tells you.
- [Sync conflicts](sync-conflicts.md): entries the server refused, and what the Owner does about them.
- [Photos and receipts](photos.md): how pictures are made smaller, queued and downloaded.
- [Problems, recovery and limits](recovery.md): spotting trouble, interrupted sync, shared PCs, known limits.
- [How sync works in detail](details.md): queue states, retries, downloads and duplicate prevention.

## Five rules to remember

1. Keep working when the status bar says **Offline**. Your entries are safe on this PC.
2. Do not enter the same thing again because it says "Not yet synced". It is already saved.
3. Connect every PC to the internet regularly. Until then, other PCs do not see its entries, and it does not see theirs.
4. Never delete, copy or move the StockFlow data folder to "fix" sync. The queue is inside it.
5. The Owner should look at **Sync conflicts** whenever that button appears.

## Source and verification

- `src/stockflow/sync/worker.py`: `SyncWorker.run_now`
- `src/stockflow/sync/outbox.py`: `enqueue()`
- `src/stockflow/services/ops/service.py`: `DocumentService.save`
- **Verified by running**: `tests/test_fault_kill.py`, `tests/test_offline_sync.py`, `tests/test_sync_worker.py` and
  `tests/test_two_pcs.py` passed on 29 December 2026. They use a stand-in for the server, not a real one.
