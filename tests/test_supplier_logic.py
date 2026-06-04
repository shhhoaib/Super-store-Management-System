import sys, os, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))
from database.db_manager import DatabaseManager
from managers.supplier_manager import SupplierManager

tmp = tempfile.NamedTemporaryFile(suffix='.db', delete=False)
tmp.close()
db = DatabaseManager(tmp.name)
db.initialize()
sm = SupplierManager(db)

sid = sm.add_supplier(name='Test Co', contact_person='John', phone='123', opening_balance=0)
print(f'Created supplier: {sid}')
sup = sm.get_supplier_by_id(sid)
code = sup['supplier_code']
print(f'Code: {code}')
assert code == 'SPL-00001'

sm.add_transaction(sid, 'purchase_invoice', 10000, reference_number='INV-001', description='Stock purchase')
sm.add_transaction(sid, 'payment_received', 5000, reference_number='RCPT-001', description='Cash received')

ledger = sm.get_ledger(sid)
assert len(ledger) == 2
for l in ledger:
    print(f"  {l['transaction_type']:20s} dr={l['debit']:>8.2f} cr={l['credit']:>8.2f} bal={l['running_balance']:>8.2f}")

sup = sm.get_supplier_by_id(sid)
print(f'Purchases: {sup["total_purchases"]}  Outstanding: {sup["outstanding_balance"]}')

rid = sm.add_recipient(sid, 'Ahmed', '0300', 'Driver', '12345', 'Employee', 'notes')
rec = sm.get_recipient(rid)
assert rec['name'] == 'Ahmed'
print(f'Recipient: {rec["name"]} ({rec["designation"]})')

stmt = sm.get_account_statement(sid)
print(f'Statement: open={stmt["opening_balance"]} close={stmt["closing_balance"]}')

purchases = sm.get_ledger(sid, transaction_type=['purchase_invoice'])
assert len(purchases) == 1

out = sm.get_outstanding_report()
assert len(out) == 1

out2 = sm.get_advance_report()
assert len(out2) == 0

db.close()
os.unlink(tmp.name)
print('ALL LOGIC TESTS PASSED')
