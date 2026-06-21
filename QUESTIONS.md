# Theory Answers

## Question 1: We need to implement a score leaderboard split by country. Which technologies would you use and why?

For a country-based score leaderboard, I would use Redis sorted sets as the primary serving layer.

The main reason is that the access pattern is ranking-oriented rather than document-oriented. A leaderboard typically needs:
- top N players for a country
- rank of a specific player
- pagination through ranked results
- potentially players around a given user
- frequent score updates

Redis sorted sets map naturally to those needs. I would keep one sorted set per country, where:
- member = `user_id`
- score = current user score

This provides a simple and efficient model for both reads and writes:
- update a score directly in the country leaderboard
- fetch top players for a country
- retrieve a user's rank within their country leaderboard

Display metadata is also an important part of the leaderboard design. I would keep the sorted set member stable, typically `user_id`, and cache lightweight denormalized profile fields such as display name and avatar in Redis alongside the leaderboard. That avoids hitting the primary database for every displayed row while also avoiding the mistake of storing mutable profile payload directly inside the sorted set member. The API could then fetch the ranked user ids from the sorted set and retrieve the associated display metadata in bulk.

Redis would be the low-latency operational serving layer, but not the only storage layer. Score updates would also be published in kafka and consumed in batches to be persisted asynchronously into SQL.

The SQL database would remain the authoritative durable store for auditability, recovery, and sensitive post-competition backend processing.

Sensitive workflows such as winner calculation would run only after the competition cutoff and after verifying that the queue has caught up with the cutoff.

## Bonus: Every time a user's balance changes, a new accounting entry is added to DynamoDB. For analytics, we want the end-of-day balance history for every active user, every day. What kind of flow or pipeline would you use?

I would publish two datasets from this pipeline because company analytics and user facing history have different access patterns.
Each accounting entry already contains the resulting balances after the operation.

I would create a `balance_history` table in dynamodb. Each time an entry is inserted to the `transaction` table, a `balance_history` entry would be upserted (if more recent than the existing last_transaction_at entry). eitheir atomically with TransactWriteItems for simplicity or through DynamoDB Stream and another consumer.

```
balance_history
- PK: user_id
- SK: business_date (YYYY-MM-DD)
- balances: coins, dollars, free_dollars
- last_transaction_at
- analytics_partition: {business_date}#{hash(user_id) % N}

GSI balances_by_date
- PK: analytics_partition
- SK: user_id
```

This table would be our User facing balance history, querried by the frontend to plot personal balance history graph.

### For company analytics dashboards and recurring business analysis:

overnight, a fleet of agents would each query a fragment of `balance_history` of the last day and enrich it with a small set of useful dimensions such as:
- user profile: free vs paying
- account age bucket
- country or main game, where analytically useful

These low-cardinality aggregates could be written to AWS Timestream. They are efficient for dashboards and avoid making `user_id` a high-cardinality time-series dimension.

To include the daily active users with no transaction, the balance_history table entry should be initialized when the user connect with the current balance. 
