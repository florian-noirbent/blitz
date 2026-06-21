SCRIPTPATH="$( cd -- "$(dirname "$0")" >/dev/null 2>&1 ; pwd -P )"

docker run -p 8000:8000 \
-v $SCRIPTPATH/dynamodb:/data/ \
amazon/dynamodb-local -jar DynamoDBLocal.jar -sharedDb -dbPath /data