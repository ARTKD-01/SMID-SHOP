import asyncio
import discord
from discord.ext import commands

CLIENT_ID = 1574864979780309032  # ID ของบอทคุณ
GUILD_ID = 1574814466116157460   # ID เซิร์ฟเวอร์ของคุณ


async def main():
    intents = discord.Intents.default()
    bot = commands.Bot(command_prefix="!", intents=intents)

    @bot.event
    async def on_ready():
        try:
            print("กำลังล้างคำสั่งทั้งหมดในเซิร์ฟเวอร์...")
            guild = discord.Object(id=GUILD_ID)

            # ล้างคำสั่งแบบ Guild (เฉพาะเซิร์ฟเวอร์นี้)
            bot.tree.clear_commands(guild=guild)
            await bot.tree.sync(guild=guild)

            # ล้างคำสั่งแบบ Global (ทั่วโลก) เผื่อไว้
            bot.tree.clear_commands(guild=None)
            await bot.tree.sync(guild=None)

            print("✅ ล้างคำสั่งเก่าทั้งหมดสำเร็จเรียบร้อยแล้ว!")
        except Exception as e:
            print(f"❌ เกิดข้อผิดพลาด: {e}")
        finally:
            await bot.close()

    await bot.start(TOKEN)


if __name__ == "__main__":
    asyncio.run(main())