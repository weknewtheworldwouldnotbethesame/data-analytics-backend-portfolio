// A small order-sync simulation. No real orders or network services are used.
using System.Globalization;

enum OrderStatus
{
    Pending,
    Synced,
    Failed
}

class Order
{
    public int Id { get; set; }
    public string Channel { get; set; } = "";
    public decimal Amount { get; set; }
    public OrderStatus Status { get; set; } = OrderStatus.Pending;
    public int Attempts { get; set; }
}

class Program
{
    static void Main()
    {
        // A dictionary connects each sales channel to its availability.
        Dictionary<string, bool> channels = new Dictionary<string, bool>
        {
            { "Website", true },
            { "Store", true },
            { "Marketplace", false }
        };

        // Add objects to a list, then access and update its first element.
        List<Order> orders = new List<Order>();
        orders.Add(new Order { Id = 1001, Channel = "Website", Amount = 100m });
        orders.Add(new Order { Id = 1002, Channel = "Store", Amount = 60m });
        orders.Add(new Order { Id = 1003, Channel = "Marketplace", Amount = 45m });
        orders.Add(new Order { Id = 1004, Channel = "Website", Amount = -5m });
        orders[0].Amount += 10m;

        int processedCount = 0;
        decimal syncedTotal = 0m;
        const int maxAttempts = 3;

        Console.WriteLine("ORDER SYNC PRACTICE");
        Console.WriteLine("Order 1001 amount updated: 100.00 -> 110.00");

        foreach (Order order in orders)
        {
            // Invalid amounts cannot succeed, so skip retries for them.
            if (order.Amount <= 0)
            {
                order.Status = OrderStatus.Failed;
            }
            else
            {
                // Nested loop: try each order up to three times.
                for (int attempt = 1; attempt <= maxAttempts; attempt++)
                {
                    order.Attempts = attempt;
                    bool succeeded = TrySyncOrder(order, channels);
                    if (succeeded)
                    {
                        order.Status = OrderStatus.Synced;
                        syncedTotal += order.Amount;
                        break; // Stop immediately; do not retry a successful order.
                    }
                    order.Status = OrderStatus.Failed;
                }
            }

            processedCount++;
            PrintOrder(order);
        }

        Console.WriteLine($"Processed: {processedCount}");
        Console.WriteLine($"Synced total: {syncedTotal.ToString("F2", CultureInfo.InvariantCulture)}");
    }

    // Two parameters; the returned bool is used by the retry loop.
    static bool TrySyncOrder(Order order, Dictionary<string, bool> channels)
    {
        // Nested decisions: check the amount before checking the channel.
        if (order.Amount > 0)
        {
            if (channels.TryGetValue(order.Channel, out bool available))
            {
                return available;
            }
        }
        return false;
    }

    static void PrintOrder(Order order)
    {
        string message;
        switch (order.Status)
        {
            case OrderStatus.Synced:
                message = "Synced";
                break;
            case OrderStatus.Failed:
                message = order.Amount <= 0 ? "Rejected: invalid amount" : "Failed: channel unavailable";
                break;
            default:
                message = "Pending";
                break;
        }
        Console.WriteLine($"Order {order.Id}: {message}; attempts={order.Attempts}");
    }
}
