# Anomaly generation

A seeded Bernoulli draw per PO chooses whether to inject one type, selected uniformly from eight choices. Frequency ranges from 0 to 0.5; realised counts vary by seed. Anomalies are intentional economic/process irregularities, never broken database references or arithmetic.

| Type | Injection |
|---|---|
| Duplicate invoice | An additional invoice with the same supplier, order, quantity, price and amount; distinct unique business number with COPY suffix; flagged/rejected, never double paid. |
| Invoice amount mismatch | Unit price increased by USD 1; line totals remain correct but disagree with PO; invoice flagged/rejected, no payment. |
| Unusual transaction amount | Ordered quantity multiplied by 20; totals and receipts remain consistent. |
| Excessive approval delay | Request approval delayed 240 hours. |
| Supplier delivery delay | Initial receipt delayed 720 hours. |
| Inventory shortage | Related sale requests one more unit than available; pending sale, no stock deducted. |
| Suspicious repeated transactions | Same supplier, product and quantity (25) across injected cases, creating a repeated economic signature when several are selected. Small profiles may contain only one such candidate. |
| Unusual purchasing pattern | Last catalogue product ordered in quantity one rather than the usual 5–99 unit distribution. |

Ground truth lives only in anomaly_labels (organization/run/case, type, entity reference). Default output features and event exports exclude this table. Keep labels isolated when preparing training datasets; later ML work must also prevent temporal and case leakage. No model training or anomaly detector is implemented. These mechanisms are illustrative hypotheses, not calibrated claims about real manufacturing behaviour.
