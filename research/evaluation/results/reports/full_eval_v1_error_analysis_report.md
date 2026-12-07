# Error Analysis Report (`full_eval_v1`)

- **Total Evaluated:** 160
- **Total Incorrect:** 34

## Error Category Distribution

| Category | Count | % of Errors |
| --- | --- | --- |
| Wrong table selection | 9 | 26.47% |
| Wrong column selection | 16 | 47.06% |
| Incorrect ORDER BY or LIMIT | 9 | 26.47% |

## Per-Question Error Details

- **A / NW-003** (Incorrect ORDER BY or LIMIT): val_valid=`True`, exec_err=`None`
- **A / NW-008** (Wrong column selection): val_valid=`True`, exec_err=`None`
- **A / NW-013** (Incorrect ORDER BY or LIMIT): val_valid=`True`, exec_err=`None`
- **A / NW-016** (Wrong column selection): val_valid=`True`, exec_err=`None`
- **A / NW-020** (Wrong column selection): val_valid=`False`, exec_err=`Column 'OrderDate' does not exist in table 'od'.`
- **B / NW-003** (Incorrect ORDER BY or LIMIT): val_valid=`True`, exec_err=`None`
- **B / NW-008** (Wrong column selection): val_valid=`True`, exec_err=`None`
- **B / NW-013** (Incorrect ORDER BY or LIMIT): val_valid=`True`, exec_err=`None`
- **B / NW-016** (Wrong column selection): val_valid=`True`, exec_err=`None`
- **C / NW-008** (Wrong column selection): val_valid=`True`, exec_err=`None`
- **C / NW-015** (Wrong column selection): val_valid=`False`, exec_err=`Column 'Freight' does not exist in table 'od'.`
- **C / NW-016** (Wrong table selection): val_valid=`False`, exec_err=`Table 'OrderDetails' does not exist in the active database schema.`
- **C / NW-020** (Wrong table selection): val_valid=`False`, exec_err=`Table 'OrderDetails' does not exist in the active database schema.; Column 'ShipDate' does not exist in table 'o'.`
- **D / NW-008** (Wrong column selection): val_valid=`True`, exec_err=`None`
- **D / NW-014** (Incorrect ORDER BY or LIMIT): val_valid=`True`, exec_err=`None`
- **D / NW-015** (Wrong table selection): val_valid=`True`, exec_err=`None`
- **D / NW-016** (Wrong table selection): val_valid=`False`, exec_err=`Table 'OrderDetails' does not exist in the active database schema.`
- **D / NW-018** (Wrong column selection): val_valid=`True`, exec_err=`None`
- **D / NW-020** (Wrong table selection): val_valid=`False`, exec_err=`Table 'OrderDetails' does not exist in the active database schema.; Column 'ShipDate' does not exist in table 'o'.`
- **A / CH-008** (Wrong column selection): val_valid=`True`, exec_err=`None`
- **A / CH-014** (Incorrect ORDER BY or LIMIT): val_valid=`True`, exec_err=`None`
- **A / CH-015** (Wrong table selection): val_valid=`True`, exec_err=`None`
- **A / CH-017** (Wrong column selection): val_valid=`True`, exec_err=`None`
- **B / CH-008** (Wrong column selection): val_valid=`True`, exec_err=`None`
- **B / CH-014** (Incorrect ORDER BY or LIMIT): val_valid=`True`, exec_err=`None`
- **B / CH-017** (Wrong column selection): val_valid=`False`, exec_err=`Column 'Name' does not exist in table 'a'.`
- **B / CH-018** (Wrong table selection): val_valid=`True`, exec_err=`None`
- **C / CH-008** (Wrong column selection): val_valid=`True`, exec_err=`None`
- **C / CH-014** (Incorrect ORDER BY or LIMIT): val_valid=`True`, exec_err=`None`
- **C / CH-015** (Wrong table selection): val_valid=`True`, exec_err=`None`
- **C / CH-017** (Wrong column selection): val_valid=`False`, exec_err=`Column 'Name' does not exist in table 'a'.`
- **D / CH-008** (Wrong column selection): val_valid=`True`, exec_err=`None`
- **D / CH-014** (Incorrect ORDER BY or LIMIT): val_valid=`True`, exec_err=`None`
- **D / CH-015** (Wrong table selection): val_valid=`True`, exec_err=`None`
