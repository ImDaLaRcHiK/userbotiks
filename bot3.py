# -*- coding: utf-8 -*-
from telethon import TelegramClient, events
from telethon.tl.functions.channels import GetFullChannelRequest
import asyncio
import re

# --- Данные аккаунта ---
api_id = 21488760
api_hash = 'eeacde77f7e85df28d98b0d1c541baa1'
phone = '+998905139450'
session_name = 'my_session'

# --- Настройки каналов ---
targets = {
    '@DosikGIFTS': {
        'group': '@chatik_DOSIK',
        'triggers': ["первые"],
        'reply': "я"
    },
    '@morshton': {
        'group': '@morshchat',
        'triggers': ["первым", "первые", "первому"],
        'reply': "e"
    }
}

# --- Создаем клиент ---
client = TelegramClient(session_name, api_id, api_hash)


# --- Функция для решения примеров ---
def solve_expression(expr: str):
    try:
        expr = expr.replace(" ", "")
        if not re.fullmatch(r"[0-9+\-*/().]+", expr):
            return None
        return str(eval(expr))
    except Exception:
        return None


@client.on(events.NewMessage(chats=list(targets.keys())))
async def handler(event):
    if event.is_channel:  # проверяем только посты в канале
        channel_username = f"@{event.chat.username}" if event.chat.username else event.chat_id
        if channel_username not in targets:
            return
        conf = targets[channel_username]
        text = event.raw_text.lower()

        auto_reply = None

        # 1. Проверка на математическое выражение
        match = re.search(r'\(?\d+(?:\s*[\+\-\*/]\s*\d+)+\)?', text)
        if match and conf['reply'] is not None:
            solved = solve_expression(match.group())
            if solved:
                auto_reply = solved
                print(f"🧮 Найден пример: {match.group()} = {solved}")

        # 2. Проверка на триггеры
        if not auto_reply:
            for trig in conf['triggers']:
                if trig.lower() in text or (trig == "первые" and re.search(r"первый.*комментарий", text)):
                    auto_reply = conf['reply']
                    print(f"🔑 Найден триггер для {channel_username}: {trig}")
                    break

        if not auto_reply:
            print(f"⏭️ Пост в {channel_username} без триггера/примера — пропущен.")
            return

        try:
            # Получаем связанную группу
            full = await client(GetFullChannelRequest(event.chat_id))
            group_id = full.full_chat.linked_chat_id

            # Ждём, пока пост появится в группе
            linked_msg = None
            for _ in range(10):  # до 10 попыток (10 сек)
                async for msg in client.iter_messages(group_id, limit=5):
                    if msg.fwd_from and msg.fwd_from.channel_post == event.id:
                        linked_msg = msg
                        break
                if linked_msg:
                    break
                await asyncio.sleep(1)

            if not linked_msg:
                print(f"⚠️ Не удалось найти связанный пост для {event.id}")
                return

            # --- Отправляем автоответ ---
            await client.send_message(
                entity=group_id,
                message=auto_reply,
                reply_to=linked_msg.id
            )
            print(f"✅ Ответ [{auto_reply}] оставлен под постом {event.id} в {channel_username}")

        except Exception as e:
            print(f"❌ Ошибка при обработке поста: {e}")


async def main():
    await client.start(phone)
    print("🚀 Бот запущен и слушает каналы:", ", ".join(targets.keys()))
    await client.run_until_disconnected()


if __name__ == "__main__":
    asyncio.run(main())
