# Getting Started

StockFlow is a desktop program for a power-loom weaving factory. It records everything from buying yarn to selling
cloth and paying workers. Each entry is made once, and the stock, the bills, the money and the reports follow from it.

A program like this is called an **ERP** (enterprise resource planning system): one program that all parts of a
business share, instead of separate notebooks that must be made to agree.

This section assumes that you have never used StockFlow. Read the pages in this order.

| Page | What you learn |
| --- | --- |
| [Who uses StockFlow](1-who-uses-it.md) | The ten modules, the four roles, and which part is yours |
| [Install and sign in](2-install-and-sign-in.md) | Installing, the first start, the first password, working without internet |
| [Screen tour](3-screen-tour.md) | The window, the menu and the status bar |
| [Lists and the Detail View](4-lists-and-detail-view.md) | Searching, filtering, exporting, and opening one record |
| [Forms and help](5-forms-and-help.md) | Filling in and saving a form, messages, and the ⓘ help |
| [Learning path](6-learning-path.md) | What to read first, second and third, and why |

## StockFlow in one minute

1. You describe the factory once: parties, cloth qualities, looms, workers, accounts. These are the **masters**.
2. Every day you record what happened: yarn came in, a beam was loaded, cloth was doffed, cloth was sold, a worker was
   paid. Each record is a **document** (also called an entry).
3. Each saved entry writes lines in up to four **books**: stock, party ledger, cash and bank, and worker ledger.
4. Lists, balances, the Dashboard and the reports are added up from those books. Nobody types a balance.

!!! note "Works with and without internet"
    StockFlow saves on your own PC first, then sends the entry to the server when there is internet. You can work for
    days without a connection. The first sign-in on a PC needs internet.

## What StockFlow does not do

- It does not read looms or scales automatically. People enter the figures.
- It does not file tax returns. It can add a sales tax percentage to invoices and report it.
- It is not a phone or web application. It runs on Windows and Linux PCs. The Windows installer needs 64-bit Windows 10
  or later.

## Source and verification

- **Verified** (source read): `src/stockflow/domain/menu.py`, `src/stockflow/services/ops/service.py`,
  `src/stockflow/services/books.py`, `packaging/windows/StockFlow.iss`.
- **Verified** (run): the posting tests, on temporary databases. See
  [Business process](../business-process/index.md).
- **Not verified**: running the program on Linux, and installing it on a clean PC.
