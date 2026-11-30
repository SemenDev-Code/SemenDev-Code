# Payout reconciliation

A processor can split one payout across several lines. The report groups by payout ID and prints only differences between the ledger and the settlement export.

From the repository root:

```sh
python -m examples.payout_reconcile.reconcile examples/payout_reconcile/expected.csv examples/payout_reconcile/settled.csv
```

P-41 balances after a fee. P-42 is missing from the export, P-43 appears only in the export, and P-44 is five cents short.

Both files use `payout_id,amount`. The command assumes a single currency with two decimal places and uses integer cents. Missing IDs stay distinct from a recorded zero. Exit status `0` means the files balance, `1` means there are differences, and `2` means the files could not be read.
