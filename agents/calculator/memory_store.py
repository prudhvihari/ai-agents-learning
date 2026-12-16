import json
import os

import psycopg
from dotenv import load_dotenv
from google.genai import types

load_dotenv()


def connect_to_database():
    return psycopg.connect(
        host=os.environ["PGHOST"],
        port=os.getenv("PGPORT", "5432"),
        dbname=os.environ["PGDATABASE"],
        user=os.environ["PGUSER"],
        password=os.environ["PGPASSWORD"],
    )


def serialize_history(history):
    saved_items = []

    for item in history:
        if isinstance(item, str):
            saved_items.append({"kind": "text", "value": item})
        elif isinstance(item, types.Content):
            saved_items.append({
                "kind": "content",
                "value": item.model_dump(mode="json", exclude_none=True),
            })
        else:
            raise TypeError(f"Unsupported history item: {type(item)}")

    return json.dumps(saved_items)


def deserialize_history(history_json):
    if not history_json:
        return []

    saved_items = json.loads(history_json)
    history = []

    for item in saved_items:
        if item["kind"] == "text":
            history.append(item["value"])
        elif item["kind"] == "content":
            history.append(types.Content.model_validate(item["value"]))
        else:
            raise ValueError(f"Unknown history item kind: {item['kind']}")

    return history


def get_history(session_id):
    with connect_to_database() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT history::text
                FROM conversation_sessions
                WHERE session_id = %s;
                """,
                (session_id,),
            )
            row = cursor.fetchone()

    if row is None:
        return []

    return deserialize_history(row[0])


def save_history(session_id, history):
    history_json = serialize_history(history)

    with connect_to_database() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO conversation_sessions (session_id, history, updated_at)
                VALUES (%s, %s::jsonb, NOW())
                ON CONFLICT (session_id)
                DO UPDATE SET
                    history = EXCLUDED.history,
                    updated_at = NOW();
                """,
                (session_id, history_json),
            )


def delete_session(session_id):
    with connect_to_database() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                "DELETE FROM conversation_sessions WHERE session_id = %s;",
                (session_id,),
            )
            return cursor.rowcount > 0