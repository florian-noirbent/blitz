# Senior Backend Engineer Test - Blitz

Source: https://blitzwincash.notion.site/Senior-Backend-Engineer-Test-Blitz-e66a8537ac794809bdcfeff89a6d58f5

## Practical Assignment

Our app contains two currencies: coins and dollars. They are stored in two balances for every user. Every time a change is performed on those balances, an accounting entry is created to keep track of money changes.

We provide a DynamoDB database containing accounting entries.

Every item represents an accounting operation for a given user. It includes information on the entry itself, like the number of coins or dollars credited. It also contains data concerning the user, like balances.

The goal is to create an API endpoint that exposes those items.

## Bootstrap

Requirements:

- `boto3`
- Python `~3.11`
- Docker to run DynamoDB Local

`assets.zip` contains:

- `assets/dynamodb/` with the local database files
- `assets/start_dynamo.sh` to run the DynamoDB Docker image
- table name `accounting-sample`

Provided bootstrap script:

```sh
SCRIPTPATH="$( cd -- "$(dirname "$0")" >/dev/null 2>&1 ; pwd -P )"

docker run -p 8000:8000 \
-v $SCRIPTPATH/dynamodb:/data/ \
amazon/dynamodb-local -jar DynamoDBLocal.jar -sharedDb -dbPath /data
```

## Expected Result

- You may choose any web framework.
- The endpoint must be available on `http://127.0.0.1:8080`.
- Startup should be as automated as possible.
- Delivery must include at least `README.md` and `QUESTIONS.md`.

## Feature: Paginated Accounting Entries Endpoint

Mandatory requirements:

- Return 20 items
- Filter by user ID
- Order by creation date
- Support pagination to fetch the next page
- Use `GET`
- Route: `api/users/{user_id}/accouting_entries`
- Return valid JSON

The exact response format is left to the implementer.

## Theory Assignment

Question 1:

We need to implement a score leaderboard split by country. Which technologies would you use and why?

Bonus:

Every time a user's balance changes, a new accounting entry is added to DynamoDB. For analytics, we want the end-of-day balance history for every active user, every day. What kind of flow or pipeline would you use?

## Annexes

### DynamoDB

Table name: `accounting-sample`

Local connection example:

```python
dynamo_resource = boto3.resource(
    "dynamodb",
    aws_access_key_id="test",
    aws_secret_access_key="test",
    region_name="us-east-1",
    endpoint_url="http://localhost:8000/",
)
```

Helpful docs:

- https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/GettingStartedDynamoDB.html
- https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/AccessingDynamoDB.html

### Provided Asset Contents

- `assets/start_dynamo.sh`
- `assets/dynamodb/shared-local-instance.db`

