# DynamoDB Table Notes

This document describes the provided local DynamoDB dataset as observed from the live `accounting-sample` table mounted from `assets/dynamodb/shared-local-instance.db`.

I derived this from:

- `DescribeTable` on the local table
- sampling live rows from the dataset
- checking recurring key/value patterns across a few hundred records

Where I am certain, I call it out as a fact. Where meaning is inferred from naming and values, I say so explicitly.

## High-confidence Facts

- Table name: `accounting-sample`
- Primary key:
  - partition key: `pk` (`S`)
  - sort key: `sk` (`S`)
- In sampled data, `sk` is always `"accounting_entry"`
- In sampled data, `pk` matches the entry UUID stored in `id`
- Each sampled item contains a top-level `user_id`
- Each sampled item contains a top-level `created_at`
- The table stores accounting-entry style events, not just current balances
- Many rows also include the resulting balances after the event

## Observed Indexes

From `DescribeTable`, the table has these GSIs:

- `gsi1-n-index` on `gsi1_n_pk` + `gsi1_n_sk`
- `gsi2-n-index` on `gsi2_n_pk` + `gsi2_n_sk`
- `gsi3-n-index` on `gsi3_n_pk` + `gsi3_n_sk`
- `gsi4-n-index` on `gsi4_n_pk` + `gsi4_n_sk`
- `gsi5-n-index` on `gsi5_n_pk` + `gsi5_n_sk`
- plus several string-key GSIs (`gsi1-index`, `gsi2-index`, `gsi3-index`, `gsi4-index`, `sk-pk-index`)

The numeric-key GSIs appear to be the useful ones for query patterns in this dataset.

## Observed Key Patterns

These patterns come directly from live rows.

- `gsi1_n_pk = accounting_entry:user:{user_id}`
  - likely the main "all entries for one user" access path
- `gsi1_n_sk = {created_at}`
  - likely supports ordering a user's entries by creation time
- `gsi2_n_pk = accounting_entry:user:{user_id}:source:{source}`
  - likely supports filtering a user's entries by source
- `gsi2_n_sk = {created_at}`
- `gsi3_n_pk = accounting_entry`
  - likely a global feed of accounting entries
- `gsi3_n_sk = {created_at}`
- `gsi4_n_pk = accounting_entry:source:{source}`
  - likely a global feed by event source
- `gsi4_n_sk = {created_at}`
- `gsi5_n_pk = accounting_entry:credit_type:coins|dollars`
  - likely categorizes entries by credited currency type
- `gsi5_n_sk = {created_at}`

## Fields Seen In Sampled Rows

Presence below comes from a 500-row sample, not the entire table.

Always present in the sample:

- `pk`
- `sk`
- `id`
- `user_id`
- `created_at`
- `source`
- `coins`
- `dollars`
- `free_dollars`
- `coins_balance`
- `dollars_balance`
- `free_dollars_balance`
- `gsi1_n_pk`
- `gsi1_n_sk`
- `gsi2_n_pk`
- `gsi2_n_sk`
- `gsi3_n_pk`
- `gsi3_n_sk`
- `gsi4_n_pk`
- `gsi4_n_sk`

Often present:

- `game_id`
- `transaction_id`
- `withdraw_dollars_balance`
- `withdraw_free_dollars_balance`
- `gsi5_n_pk`
- `gsi5_n_sk`
- `match_id`

Rare but present:

- `withdraw`

## What I Understand Each Field To Mean

## Core Identity

- `id`
  - high confidence: accounting entry identifier
  - evidence: UUID-looking value, mirrors `pk`
- `pk`
  - high confidence: table partition key
  - observed value equals `id` in sampled rows
- `sk`
  - high confidence: table sort key
  - observed constant value `"accounting_entry"`
- `user_id`
  - high confidence: user identifier for the entry
  - present on every sampled row

## Time

- `created_at`
  - high confidence: creation timestamp for the accounting entry
  - stored as a stringified Unix timestamp
- `gsi1_n_sk`, `gsi2_n_sk`, `gsi3_n_sk`, `gsi4_n_sk`, `gsi5_n_sk`
  - high confidence: timestamp-based numeric sort keys
  - inferred usage: time ordering within each index

## Entry Amounts

- `coins`
  - high confidence: coin amount impacted by the entry
  - inferred semantics: delta applied by this event, not the resulting total
  - can be positive, negative, zero, or `null`
- `dollars`
  - high confidence: dollar amount impacted by the entry
  - inferred semantics: delta applied by this event
  - can be positive, negative, zero, or `null`
- `free_dollars`
  - high confidence: free-dollar amount impacted by the entry
  - inferred semantics: delta applied by this event
  - can be positive, negative, zero, or `null`
- `withdraw`
  - medium confidence: requested/processed withdrawal amount for withdrawal-related events
  - evidence: only appears on `withdraw_request` / `withdraw_cancel` style rows

## Resulting Balances

- `coins_balance`
  - high confidence: resulting coin balance after the entry
- `dollars_balance`
  - high confidence: resulting dollar balance after the entry
- `free_dollars_balance`
  - high confidence: resulting free-dollar balance after the entry
- `withdraw_dollars_balance`
  - medium confidence: resulting balance in a withdrawal-related dollar bucket
- `withdraw_free_dollars_balance`
  - medium confidence: resulting balance in a withdrawal-related free-dollar bucket

## Business Classification

- `source`
  - high confidence: business event type for the entry
  - observed examples:
    - `contest_price_dollars`
    - `deposit_dollars`
    - `game_entry_fee_coins`
    - `game_entry_fee_dollars`
    - `game_prize_coins`
    - `game_prize_dollars`
    - `league_coins`
    - `whee_prize_coins`
    - `wheel_entry_coins`
    - `withdraw_request`
    - `withdraw_cancel`
- `game_id`
  - high confidence: game title associated with the event when applicable
  - observed examples:
    - `21Blitz`
    - `BallBlast`
    - `ColorRoad`
    - `FlappyDunk`
    - `HelixJump`
    - `KlondikeSolitaire`
    - `RollyVortex`
- `match_id`
  - medium confidence: match/tournament/session identifier when the source is match-related
- `transaction_id`
  - medium confidence: external payment or wallet transaction identifier when relevant

## Index Helper Fields

- `gsi1_n_pk`
  - high confidence: denormalized user-query partition key
- `gsi2_n_pk`
  - high confidence: denormalized user-plus-source partition key
- `gsi3_n_pk`
  - high confidence: denormalized global entry partition key
- `gsi4_n_pk`
  - high confidence: denormalized global-by-source partition key
- `gsi5_n_pk`
  - medium confidence: denormalized partition key by credited currency family

## Important Correction

`user_id` does exist in the real DynamoDB table data.

I confirmed that by scanning live rows from the mounted local snapshot. It may not have been visible in the Notion annex table you were looking at, but it is present as a top-level attribute in the actual stored items and is also encoded again inside `gsi1_n_pk` and `gsi2_n_pk`.

## Example Row Shape

Representative example from the live dataset:

```json
{
  "id": "bd209f13-4931-4ccb-9ecf-d18e32f0e4be",
  "pk": "bd209f13-4931-4ccb-9ecf-d18e32f0e4be",
  "sk": "accounting_entry",
  "user_id": "yCEErVnmEFTBnX0dSqmc2tnKsyJ3",
  "created_at": "1625039093",
  "source": "game_entry_fee_dollars",
  "coins": "2",
  "dollars": "-23",
  "free_dollars": "-2",
  "coins_balance": "110",
  "dollars_balance": "17092",
  "free_dollars_balance": "14078",
  "game_id": "FlappyDunk",
  "gsi1_n_pk": "accounting_entry:user:yCEErVnmEFTBnX0dSqmc2tnKsyJ3",
  "gsi1_n_sk": "1625039093"
}
```

## API-Relevant Conclusion

For the assignment endpoint, the cleanest direct query path is:

- use `gsi1-n-index`
- `gsi1_n_pk = accounting_entry:user:{user_id}`
- sort by `gsi1_n_sk` descending
- paginate with DynamoDB `LastEvaluatedKey`

That is the main reason the current scaffold queries by `user_id` using `gsi1-n-index` instead of scanning the table.
