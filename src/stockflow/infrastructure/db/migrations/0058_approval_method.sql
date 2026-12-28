-- 0058: how a payment invoice was approved (Owner Signature, or Direct Digital Approval).
ALTER TABLE payment_invoice ADD COLUMN approval_method TEXT;
