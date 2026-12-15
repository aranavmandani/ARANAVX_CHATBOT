import os
import sqlite3

DB_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "chatbot.db"))

class Database:

    def __init__(self, db_name=DB_PATH):

        # Connect to SQLite database
        self.connection = sqlite3.connect(
            db_name,
            check_same_thread=False
        )

        # Create required tables
        self.create_tables()

    def create_tables(self):

        cursor = self.connection.cursor()

        # Create conversations table {id, title}
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS conversations (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                user_id INTEGER
            )
        """)

        # Add user_id to existing databases if it is running
        cursor.execute("""PRAGMA table_info(conversations)""")
        columns = [column[1] for column in cursor.fetchall()]

        if "user_id" not in columns:
            cursor.execute("""
                ALTER TABLE conversations
                ADD COLUMN user_id INTEGER
            """)

        # Create messages table {id, conversation_id, role, content}
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                conversation_id TEXT NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                FOREIGN KEY (conversation_id)
                    REFERENCES conversations(id)
            )
        """)

        self.connection.commit()


    def save_conversation(self, chat_id, title, user_id):

        cursor = self.connection.cursor()

        cursor.execute(
            """
            SELECT user_id
            FROM conversations
            WHERE id = ?
            """,
            (chat_id,)
        )

        existing = cursor.fetchone()

        if existing is not None:

            # Prevent unauthorized ownership changes
            if existing[0] != user_id:

                raise PermissionError(
                    "Conversation access denied."
                )

            cursor.execute(
                """
                UPDATE conversations
                SET title = ?
                WHERE id = ? AND user_id = ?
                """,
                (title, chat_id, user_id)
            )

        else:

            cursor.execute(
                """
                INSERT INTO conversations (
                    id, title, user_id
                )
                VALUES (?, ?, ?)
                """,
                (chat_id, title, user_id)
            )

        self.connection.commit()



    def save_message(self, conversation_id, role, content, user_id):
        cursor = self.connection.cursor()

        # Verify that this conversation belongs to the user
        cursor.execute("""
            SELECT 1 FROM conversations
            WHERE id = ? AND user_id = ?
        """, (conversation_id, user_id))

        if cursor.fetchone() is None:
            raise PermissionError("Conversation access denied.")

        cursor.execute("""
            INSERT INTO messages (conversation_id, role, content)
            VALUES (?, ?, ?)
        """, (conversation_id, role, content))

        self.connection.commit()


    def get_conversations(self, user_id):
        cursor = self.connection.cursor()

        cursor.execute("""
            SELECT id, title
            FROM conversations
            WHERE user_id = ?
            ORDER BY rowid
        """, (user_id,))

        return cursor.fetchall()


    def get_messages(self, conversation_id, user_id):
        cursor = self.connection.cursor()

        cursor.execute("""
            SELECT m.role, m.content
            FROM messages AS m
            JOIN conversations AS c
                ON c.id = m.conversation_id
            WHERE m.conversation_id = ?
            AND c.user_id = ?
            ORDER BY m.id
        """, (conversation_id, user_id))

        return cursor.fetchall()


    def delete_conversation(self, chat_id, user_id):
        cursor = self.connection.cursor()

        # Delete messages only if the user owns the conversation
        cursor.execute("""
            DELETE FROM messages
            WHERE conversation_id = ?
            AND EXISTS (
                SELECT 1 FROM conversations
                WHERE id = ? AND user_id = ?
            )
        """, (chat_id, chat_id, user_id))

        cursor.execute("""
            DELETE FROM conversations
            WHERE id = ? AND user_id = ?
        """, (chat_id, user_id))

        self.connection.commit()


    def rename_conversation(self, chat_id, new_title, user_id):
        cursor = self.connection.cursor()

        cursor.execute("""
            UPDATE conversations
            SET title = ?
            WHERE id = ? AND user_id = ?
        """, (new_title, chat_id, user_id))

        self.connection.commit()
