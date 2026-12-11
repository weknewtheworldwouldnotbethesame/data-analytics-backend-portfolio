# C# 2 — Order Sync Practice

A small console program that processes four sample orders. It updates an order amount, retries unavailable channels, rejects an invalid amount, and prints a summary. It is a simulation: it does not call real services or save real orders.

## Run

Install the .NET 10 SDK, open this folder in VS Code, and run:

```powershell
dotnet run --project OrderSyncPractice.csproj
```

No packages or user input are needed. Change the sample orders or the channel availability values in `Program.cs` to try other results.

## Rubric

The folder did not exist before this work, so all requirements started at 0/1.

| Requirement | Score | Evidence in `Program.cs` | Missing |
|---|---:|---|---|
| Modify at least two variables | 1/1 | `processedCount++` and `syncedTotal += order.Amount`; the first order amount also changes | None |
| Use a struct or enum | 1/1 | `OrderStatus` enum: Pending, Synced, Failed | None |
| Function with at least two parameters | 1/1 | `TrySyncOrder(order, channels)` is defined and called | None |
| Function returns a value | 1/1 | `TrySyncOrder` returns a `bool`, used in `if (succeeded)` | None |
| Nested decisions | 1/1 | Amount `if` contains a channel lookup `if` in `TrySyncOrder` | None |
| Switch statement | 1/1 | `PrintOrder` switches on `order.Status` | None |
| Nested loops | 1/1 | `foreach` over orders contains the retry `for` loop | None |
| Efficient loop | 1/1 | `break` stops retries after success; invalid amounts skip retries | None |
| List/array operations | 1/1 | `List<Order>`, four `Add` calls and `orders[0]` access/update | None |
| Dictionary | 1/1 | `Dictionary<string, bool>` stores channel availability; `TryGetValue` reads it | None |

Self-assessment: **10/10**. The instructor assigns the final score.

## Check results

See [verification.txt](verification.txt) for the actual build and program output.

- Order 1001: amount changes from 100 to 110; succeeds after one attempt.
- Order 1002: succeeds after one attempt.
- Order 1003: unavailable channel; stops after three failed attempts.
- Order 1004: negative amount; rejected without any attempts.
- Final values: **4 processed**, **170.00 synced total**.

The retry loops perform 5 attempts instead of 12 (four orders times three attempts). The two successful orders each skip two retries, and the invalid order skips all three. In this simple simulation, channel availability stays fixed during the run.
