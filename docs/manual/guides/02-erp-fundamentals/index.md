# ERP Fundamentals

These ideas are the same on every StockFlow screen. Learn them once and each new screen becomes easy.

| Page | The question it answers |
| --- | --- |
| [Masters and documents](1-masters-and-documents.md) | What is a list of things, and what is a record of an event? |
| [Saving an entry](2-saving.md) | What exactly happens when I press Save? |
| [The four books](3-four-books.md) | Where do stock figures and balances come from? |
| [Edit, cancel and delete](4-edit-cancel-delete.md) | How do I correct a mistake? |
| [The offline idea](5-offline-idea.md) | What is safe when there is no internet? |

## The whole idea in one picture

```mermaid
flowchart LR
    M["Masters<br/>who, what, where"] --> D["Document<br/>what happened"]
    D --> S["Stock book"]
    D --> L["Party ledger"]
    D --> C["Cash and bank book"]
    D --> W["Worker ledger"]
    S --> R["Lists, balances,<br/>Dashboard, reports"]
    L --> R
    C --> R
    W --> R
```

A document writes only in the books it touches. A Beam Loading changes only stock. A sale changes stock and the party ledger.

## Five rules to remember

1. **Enter an event once.** Never type the same purchase in two places.
2. **Nobody types a balance.** Every balance is a sum of lines.
3. **Nothing is deleted.** A mistake is reversed, and both the mistake and the correction stay visible.
4. **All or nothing.** An entry is saved completely, or not at all.
5. **The order matters.** You cannot sell cloth that was never doffed, or load a beam that was never received.

## Source and verification

- **Verified** (source read): `src/stockflow/services/ops/service.py`, `src/stockflow/services/books.py`,
  `src/stockflow/services/posting.py`.
