import psycopg

connection = psycopg.connect(
    host="localhost",
    port=5432,
    dbname="chatbot_db",
    user="postgres"
)

cursor = connection.cursor()

# Create a conversation
cursor.execute(
    "INSERT INTO conversations (title) VALUES (%s) RETURNING id",
    ("Python Learning Chat",)
)

conversation_id = cursor.fetchone()[0]

# Save user message
cursor.execute(
    """
    INSERT INTO messages (conversation_id, role, content)
    VALUES (%s, %s, %s)
    """,
    (conversation_id, "user", "What is Python?")
)

# Save AI response
cursor.execute(
    """
    INSERT INTO messages (conversation_id, role, content)
    VALUES (%s, %s, %s)
    """,
    (conversation_id, "assistant", "Python is a programming language.")
)

connection.commit()

print("Conversation and messages saved!")
print("Conversation ID:", conversation_id)

cursor.close()
connection.close()