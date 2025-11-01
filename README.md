How to START APP with Docker:

1. create .env like .env.example

2. in terminal:
   docker compose up -d db
   docker compose run fastapi_app alembic upgrade head
   docker compose up

3. Open in your browser:
   http://localhost:8000/docs

How to use:
On the docs page we have two routes:

    GET /cases/newest_resources_id/{id}:
        In this route, we insert our dataset identification number. For example, in the task this one:
        7e659fca-90c7-4002-bd96-00f9dbbbd251

        The response will return the ID of the newest resource. For example, for our index number we get:
        f5497b53-0882-4d13-aa8f-755d37220474

    Then we go to another route:

    POST /cases/add_cases_bulk/:
        In this route, we insert the required resource ID or several, for example the one we got earlier:

        [
        "f5497b53-0882-4d13-aa8f-755d37220474"
        ]

        Or for two and more tasks
        [
        "f5497b53-0882-4d13-aa8f-755d37220474",
        "326bc997-b5ce-432a-aad5-07a242a7ee54"
        ]

        You can also specify:
        batch_size (how many records the DB will insert at once DB insert)
        max_cvs_rows (the number of rows from the CSV to add to the DB, or None to add all)

        After sending the request, the data will start adding to the database in the background.

How it works:

    GET /cases/newest_resources_id/{id} uses `add_cases_by_res_id` in `services.py`:

        1. Make a request to the desired URL and get a JSON response.
        2. Extract the `resources` array from the JSON.
        3. Iterate over the `archiver` field in each resource, take the `updated` or `created` date, and find the maximum date.
        4. Return the ID of the resource that has the latest date.

    **POST /cases/add_cases_bulk/:

        1. In process_res_ids, create as many asincio tasks as there are resource IDs and call add_cases_by_res_id for each. All tasks are started in parallel.
        2. Extract the CSV URL from the JSON under `result`.
        3. Download the CSV file and read its bytes into a `BytesIO` object.
        4. Initialize `total_inserted` to track how many records have been inserted.
        5. Set `chunksize` for iterating over the CSV with pandas.
        6. Read the CSV in a loop, splitting columns by `\t`.
        7. Check the `max_rows` limit and slice the chunk to the needed number of records.
        8. Iterate over each row in the chunk, creating a dictionary for each record; use helper functions to replace empty fields with `None` and parse dates.
        9. Add a hash to each record via the `Case` model to ensure uniqueness.
        10. Append the record to `batch` (our list for bulk insert).
        11. Insert all records in `batch` into the database.
        12. Check if `total_inserted` has reached or exceeded `max_rows`.
        13. Commit the inserted records for this chunk (iteration).
