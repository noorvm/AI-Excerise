from neonize.client import NewClient
from neonize.events import MessageEv
from neonize.utils.message import extract_text

client = NewClient("session.db")  # Stores your QR login session automatically

@client.event(MessageEv)
def on_message(client: NewClient, event: MessageEv):
    chat_jid = str(event.Info.MessageSource.Chat)
    sender_jid = str(event.Info.MessageSource.Sender)
    text = extract_text(event.Message)
    print(f"CHAT: {chat_jid} | SENDER: {sender_jid} | TEXT: {text}")

client.connect()