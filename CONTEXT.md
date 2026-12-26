# Store Atlas

Store Atlas brings the sales files of a retail company's stores together, so the company can compare stores, spot problems and trust the figures. This file fixes the words used for that in the product, the code and the issues.

The existing pipeline still uses older words, such as "transaction" for a receipt line. New work uses the words below.

## Language

### Who and where

**Organization**:
A retail company that uses Store Atlas. Its data is separate from every other organization's data.
_Avoid_: Tenant, client, account, company

**Store**:
One physical shop of an organization.
_Avoid_: Branch, location, outlet

**Region**:
A group of stores that an organization names itself. A store's current region applies to all its figures, past ones included.
_Avoid_: Area, district, territory

**Till**:
One checkout point in a store that prints its own receipt numbers.
_Avoid_: Register, terminal, POS

### Roles

**Organization administrator**:
A person who runs Store Atlas for one organization. Sees all its stores and manages its files, mappings, categories, users and store grants.
_Avoid_: Company administrator, admin, owner

**Store manager**:
A person who reads the figures and rejected rows of the stores granted to them, and changes nothing.
_Avoid_: Viewer, store user

**Platform administrator**:
A person who sets up organizations and their first administrators and follows the status of imports, without seeing any organization's sales or files. Belongs to no organization.
_Avoid_: Superuser, super admin

**Store grant**:
The permission for one store manager to see one store of their organization.
_Avoid_: Assignment, access rule

### Files

**POS source**:
A till system whose exports share one file format. A store uses one POS source at a time.
_Avoid_: POS type, vendor, feed

**Mapping**:
The rules that translate the columns, store numbers and category names of one POS source into the standard ones.
_Avoid_: Schema, template, config

**Import**:
One uploaded file and everything that happened to it.
_Avoid_: Batch, load, upload job

**Rejected row**:
A row of an imported file that was left out of the figures, kept with the reason.
_Avoid_: Error, bad record

### Sales

**Receipt**:
One checkout at one store, with one or more receipt lines. It is identified by its organization, store, till if known, date and receipt number.
_Avoid_: Transaction, order, basket

**Receipt line**:
One product on a receipt, sold or returned.
_Avoid_: Transaction, item, position

**Incomplete receipt**:
A receipt that counts in the figures although at least one of its lines was rejected.
_Avoid_: Partial receipt, broken receipt

**Sale**:
A receipt with at least one product sold. A receipt that only takes products back is not a sale.
_Avoid_: Transaction, purchase, order

**Return**:
A receipt line for a product taken back. Its amount is negative.
_Avoid_: Refund, cancellation, void

**Product**:
Something sold, as one POS source knows it, by its product number or, without one, its name. The same goods in two POS sources are two products.
_Avoid_: Article, item, SKU

**Category**:
An entry in an organization's own list of product groups. The category names of every POS source are assigned to it.
_Avoid_: Product group, department

### Figures

**Revenue**:
What customers paid, including VAT, after discounts and minus returns.
_Avoid_: Turnover, gross sales, total amount

**Net revenue**:
Revenue without VAT, known only for receipt lines whose file states the VAT rate.
_Avoid_: Net sales

**Average sale value**:
The amount paid on sales divided by the number of sales. Receipts that only contain returns are left out of both.
_Avoid_: Average transaction value, average order value, basket size

### Attention

**Opening day**:
A day on which a store is expected to sell, according to its usual weekdays, the public holidays of its federal state and its closures.
_Avoid_: Business day, working day, trading day

**Closure**:
A planned period in which a store does not open, such as a renovation.
_Avoid_: Downtime, outage

**Usual week**:
What a store would normally take on the opening days of a given week, judged from its own recent history.
_Avoid_: Baseline, forecast, target

**Attention list**:
The stores that have a sales alert or a data gap in the latest complete week.

**Sales alert**:
A store's complete week in which revenue is far below the usual week, or the return rate far above what is usual for the store. A week with a data gap has none.
_Avoid_: Anomaly, warning, incident

**Unusual rise**:
A store's complete week with revenue far above the usual week. It is shown but does not put the store on the attention list.
_Avoid_: Positive anomaly, spike

**Data gap**:
A store's week in which sales data is missing: an opening day without any receipts, or too many rejected rows.
_Avoid_: Missing data, data error, outage

**Return rate**:
The value of returned products divided by the value of products sold.
_Avoid_: Refund rate
