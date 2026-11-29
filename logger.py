import discord

GREEN = 0x00FF00
RED = 0xFF0000
BLUE = 0x0099FF
LINE_BANNER = (
    "https://cdn.discordapp.com/attachments/1373550875435470869/1425151020786516068/"
    "animated-line-image-0379.gif?ex=68e68ad1&is=68e53951&hm=ed1b9b92dc843c844f8c09e71bb8921355678513012342c17b5b4de046972465&"
)


class Logger:
    @staticmethod
    async def send_topup_log(user, amount: float, balance: float, link: str, log_channel, owner_name: str = "ไม่ทราบ"):
        if not log_channel:
            return
        embed = discord.Embed(
            title="``💰`` แจ้งเตือนเติมเงินสำเร็จ",
            description=(
                f"``👤`` **ผู้ใช้:** **{user.mention}**\n"
                f"``💰`` **เติมเงินจำนวน:** **``{amount} บาท``**\n"
                f"``💳`` **ยอดเงินคงเหลือ:** **``{balance:.2f} บาท``**\n"
                f"``🧧`` **ชำระโดย:** `{owner_name}`\n"
                f"``🔗`` **ลิงก์: [คลิกที่นี่]({link})**"
            ),
            color=GREEN,
        )
        embed.set_image(url="https://cdn.jsdelivr.net/gh/twitter/twemoji@14.0.2/assets/72x72/1f4b0.png")
        embed.set_thumbnail(url=user.display_avatar.url)
        await log_channel.send(embed=embed)

    @staticmethod
    async def send_product_purchase_log(
        user, product_name: str, price: float, balance: float, log_channel, product_emoji: str = "📦", quantity: int = 1
    ):
        if not log_channel:
            return
        embed = discord.Embed(
            title="``📦`` แจ้งเตือนลูกค้าซื้อไอดีเกม",
            description=(
                f"``👤`` **ผู้ใช้:** **{user.mention}**\n"
                f"``{product_emoji}`` **สินค้า:** **``{product_name}``**\n"
                f"``📦`` **จำนวน:** **``{quantity} ชิ้น``**\n"
                f"``💰`` **ราคารวม:** **``{price} บาท``**\n"
                f"``💳`` **ยอดคงเหลือ:** **``{balance:.2f} บาท``**\n"
            ),
            color=BLUE,
        )
        embed.set_image(url=LINE_BANNER)
        embed.set_thumbnail(url=user.display_avatar.url)
        await log_channel.send(embed=embed)

    @staticmethod
    async def send_balance_log(admin, user, amount: float, balance: float, action: str, log_channel):
        if not log_channel:
            return
        action_text = "เพิ่ม" if amount > 0 else "ลด"
        color = GREEN if amount > 0 else RED
        amount_text = f"+{amount}" if amount > 0 else str(amount)

        embed = discord.Embed(
            title="``🏛️`` แอดมินจัดการยอดเงิน",
            description=(
                f"``👑`` **แอดมิน:** **{admin.mention}**\n"
                f"``👤`` **ผู้ใช้:** **{user.mention}**\n"
                f"``💰`` **จำนวน:** **``{amount_text} บาท``**\n"
                f"``💳`` **ยอดคงเหลือ:** **``{balance:.2f} บาท``**\n"
                f"``📝`` **ได้ทำการ:** **``{action_text}ยอดเงินสำเร็จ``**"
            ),
            color=color,
        )
        embed.set_image(url=LINE_BANNER)
        embed.set_thumbnail(url=user.display_avatar.url)
        await log_channel.send(embed=embed)