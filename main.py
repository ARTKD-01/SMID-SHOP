import asyncio
import datetime
import json
import os
import random
from typing import Optional
import aiofiles
import discord
from discord import app_commands
from discord.ext import commands

from myserver import server_on
from logger import Logger
from topup.topup_true_wallet import TopupSystem

# ==========================================
# ⚙️ CONFIGURATION & CONSTANTS
# ==========================================
OWNER_IDS = {1269295465183055914}
LOG_TOPUP_CHANNEL_ID = 1574816531559354478
LOG_BUY_CHANNEL_ID = 1574817453882474576
LOG_RESTOCK_CHANNEL_ID = 1575602643982753822
GUILD_ID = 1574814466116157460

CONFIG_FILE_PATH = "./data/bot_config.json"
IMG_BANNER = (
    "https://cdn.discordapp.com/attachments/1373550875435470869/1425151020786516068/"
    "animated-line-image-0379.gif?ex=68e68ad1&is=68e53951&hm=ed1b9b92dc843c844f8c09e71bb8921355678513012342c17b5b4de046972465&"
)
SHOP_MAIN_BANNER = (
    "https://cdn.discordapp.com/attachments/1559988189861773377/1574824423737921721/"
    "Gemini_Generated_Image_qxwypuqxwypuqxwy.jfif?ex=6b070d09&is=6b05bb89&hm=da872593e6bdcf1c53f7943e73ac4e677b49d41a89566dad9652d370bc68dc6d&"
)

bot_config = {
    "truemoneyPhone": "0816382327",
    "bankPromptPay": "212-8-85877-9",
    "bankAccountName": "จิตติพัฒน์ งามประโคน",
    "bankQrUrl": (
        "https://cdn.discordapp.com/attachments/1566767561712996513/1566773693038993408/"
        "77_20260430220355.png?ex=6aed0ef5&is=6aebbd75&hm=404124f10de62c14369833815b32fb45108e40905744d9c4b368655fc9b9aa68&"
    ),
    "topupChannelId": str(LOG_TOPUP_CHANNEL_ID),
    "buyChannelId": str(LOG_BUY_CHANNEL_ID),
    "restockChannelId": str(LOG_RESTOCK_CHANNEL_ID),
    "restockRoleId": None,
}

topup_system: Optional[TopupSystem] = None


def format_thai_datetime() -> str:
    now = datetime.datetime.now()
    thai_year = now.year + 543
    return f"{now.day}/{now.month}/{thai_year} {now.strftime('%H:%M')}"


async def load_json(file_path: str):
    try:
        async with aiofiles.open(file_path, mode="r", encoding="utf-8") as f:
            content = await f.read()
            return json.loads(content)
    except FileNotFoundError:
        return None
    except Exception:
        return None


async def save_json(file_path: str, data) -> None:
    try:
        parent = os.path.dirname(file_path)
        if parent:
            os.makedirs(parent, exist_ok=True)
        async with aiofiles.open(file_path, mode="w", encoding="utf-8") as f:
            await f.write(json.dumps(data, indent=2, ensure_ascii=False))
    except Exception:
        pass


async def init_bot_config() -> None:
    global bot_config, topup_system
    loaded = await load_json(CONFIG_FILE_PATH)
    if isinstance(loaded, dict):
        bot_config = {**bot_config, **loaded}
    else:
        await save_json(CONFIG_FILE_PATH, bot_config)

    topup_system = TopupSystem(
        phone_number=bot_config.get("truemoneyPhone", ""),
        database_path="./data",
    )


async def load_categories() -> list:
    file_path = "./data/categories.json"
    categories = await load_json(file_path)
    if not categories:
        categories = [
            {
                "id": "cat_green",
                "name": "หมวดหมู่: เงินเขียว",
                "description": "รวมบริการเงินเขียว",
                "emoji": "🟢",
                "products": [
                    {"id": "1", "name": "เงินเขียว 10k", "description": "บริการเงินเขียว 10k", "price": 0},
                    {"id": "2", "name": "เงินเขียว 100k", "description": "บริการเงินเขียว 100k", "price": 0},
                    {"id": "3", "name": "เงินเขียว 1M", "description": "บริการเงินเขียว 1M", "price": 0},
                ],
            },
            {
                "id": "cat_red",
                "name": "หมวดหมู่: เงินแดง",
                "description": "รวมบริการเงินแดง",
                "emoji": "🔴",
                "products": [
                    {"id": "4", "name": "เงินแดง 1k", "description": "บริการเงินแดง 1k", "price": 0},
                    {"id": "5", "name": "เงินแดง 5k", "description": "บริการเงินแดง 5k", "price": 0},
                    {"id": "6", "name": "เงินแดง 10k", "description": "บริการเงินแดง 10k", "price": 0},
                ],
            },
        ]
        await save_json(file_path, categories)
    return categories


async def save_categories(categories: list) -> None:
    await save_json("./data/categories.json", categories)


async def get_product_stock(product_id: str) -> dict:
    file_path = f"./products/stock/product{product_id}.json"
    stock = await load_json(file_path)
    if not stock:
        stock = {"price": 0, "stock": [], "sold": 0}
        await save_json(file_path, stock)
    return stock


async def save_product_stock(product_id: str, data: dict) -> None:
    await save_json(f"./products/stock/product{product_id}.json", data)


async def get_user_money(user_id: int | str) -> float:
    user_data = await topup_system.get_user_data(user_id)
    return float(user_data.get("point", 0))


async def save_purchase_history(user_id: int | str, product_name: str, product_data: str, price: float) -> None:
    file_path = f"./sold/userBuy_{user_id}.json"
    os.makedirs("./sold", exist_ok=True)
    history = await load_json(file_path) or {"purchases": []}
    history["purchases"].append(
        {
            "productName": product_name,
            "productData": product_data,
            "price": price,
            "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        }
    )
    await save_json(file_path, history)


def parse_partial_emoji(emoji_str: Optional[str], fallback: str = "📁") -> discord.PartialEmoji | str:
    if not emoji_str:
        return fallback
    s = emoji_str.strip()
    if s.startswith("<") and s.endswith(">"):
        animated = s.startswith("<a:")
        inner = s[3:-1] if animated else s[2:-1]
        parts = inner.split(":")
        if len(parts) == 2 and parts[1].isdigit():
            return discord.PartialEmoji(name=parts[0], id=int(parts[1]), animated=animated)
    return s


# ==========================================
# 🎨 UI COMPONENTS (MODALS, SELECTS, VIEWS)
# ==========================================
class TrueMoneyModal(discord.ui.Modal, title="🧧 : เติมเงินด้วยซองอั่งเปา"):
    truemoney_link = discord.ui.TextInput(
        label="🧧 : วางลิงค์ซองอั่งเปา",
        placeholder="https://gift.truemoney.com/campaign/?v=...",
        required=True,
        style=discord.TextStyle.short,
    )

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        link = self.truemoney_link.value.strip()
        result = await topup_system.process_topup(interaction.user.id, link)

        if result.get("success"):
            embed = discord.Embed(
                title="``✅`` เติมเงินสำเร็จ!",
                description=(
                    f"``💰`` **จำนวนเงิน:** **``{result['amount']} บาท``**\n"
                    f"``💳`` **ยอดคงเหลือ:** **``{result['userPoints']:.2f} บาท``**\n"
                    f"``🧧`` **ชำระโดย:** `{result['ownerName']}`"
                ),
                color=0x00FF00,
            )
            embed.set_image(url=IMG_BANNER)
            await interaction.followup.send(embed=embed, ephemeral=True)

            try:
                log_ch_id = int(bot_config.get("topupChannelId") or LOG_TOPUP_CHANNEL_ID)
                log_channel = interaction.client.get_channel(log_ch_id) or await interaction.client.fetch_channel(log_ch_id)
                if log_channel:
                    date_str = format_thai_datetime()
                    log_embed = discord.Embed(
                        title="💰 แจ้งเตือนเติมเงินด้วยซองอั่งเปาสำเร็จ",
                        description=(
                            f"👤 **ผู้ใช้:** {interaction.user.mention} (`{interaction.user.id}`)\n"
                            f"💰 **เติมเงินจำนวน:** `{result['amount']} บาท`\n"
                            f"💳 **ยอดเงินคงเหลือ:** `{result['userPoints']:.2f} บาท`\n"
                            f"🧧 **ช่องทาง:** `TrueMoney Wallet (ซองอั่งเปา)`\n"
                            f"🔗 **ลิงก์ซอง:** `{result.get('giftLink') or link}`\n"
                            f"📅 **วันที่ทำรายการ:** `{date_str}`"
                        ),
                        color=0x00FF00,
                    )
                    log_embed.set_thumbnail(url=interaction.user.display_avatar.url)
                    log_embed.set_image(url=IMG_BANNER)
                    await log_channel.send(embed=log_embed)
            except Exception:
                pass
        else:
            err_embed = discord.Embed(
                title="``❌`` เติมเงินไม่สำเร็จ",
                description=f"**```{result.get('message', 'เกิดข้อผิดพลาด')}```**",
                color=0xFF0000,
            )
            await interaction.followup.send(embed=err_embed, ephemeral=True)


class BankSlipModal(discord.ui.Modal, title="เติมผ่านธนาคาร"):
    bank_amount = discord.ui.TextInput(
        label="จำนวนเงินที่โอน (บาท)",
        placeholder="เช่น 50, 100, 500",
        required=True,
        style=discord.TextStyle.short,
    )
    slip_note = discord.ui.TextInput(
        label="ลิงก์รูปสลิปหรือหมายเหตุการโอน",
        placeholder="วางลิงก์รูปภาพสลิป (หรือเวลาโอน)",
        required=True,
        style=discord.TextStyle.short,
    )

    async def on_submit(self, interaction: discord.Interaction):
        try:
            amount = float(self.bank_amount.value.strip())
        except ValueError:
            amount = -1

        if amount <= 0:
            return await interaction.response.send_message(
                embed=discord.Embed(
                    title="``❌`` จำนวนเงินไม่ถูกต้อง",
                    description="กรุณากรอกตัวเลขจำนวนเงินให้ถูกต้อง",
                    color=0xFF0000,
                ),
                ephemeral=True,
            )

        await interaction.response.defer(ephemeral=True)
        user_data = await topup_system.add_points_to_user(interaction.user.id, amount)
        date_str = format_thai_datetime()
        slip_url = self.slip_note.value.strip()

        try:
            log_ch_id = int(bot_config.get("topupChannelId") or LOG_TOPUP_CHANNEL_ID)
            log_channel = interaction.client.get_channel(log_ch_id) or await interaction.client.fetch_channel(log_ch_id)
            if log_channel:
                slip_embed = discord.Embed(
                    title="💰 แจ้งเตือนเติมเงินผ่านธนาคารสำเร็จ",
                    description=(
                        f"👤 **ผู้ใช้:** {interaction.user.mention} (`{interaction.user.id}`)\n"
                        f"💰 **เติมเงินจำนวน:** `{amount:.2f} บาท`\n"
                        f"💳 **ยอดเงินคงเหลือ:** `{user_data['point']:.2f} บาท`\n"
                        f"💳 **ช่องทาง:** `PromptPay QR`\n"
                        f"🖼️ **สลิป/หมายเหตุ:** `{slip_url}`\n"
                        f"📅 **วันที่ทำรายการ:** `{date_str}`"
                    ),
                    color=0x00FF00,
                )
                slip_embed.set_thumbnail(url=interaction.user.display_avatar.url)
                if slip_url.startswith(("http://", "https://")):
                    slip_embed.set_image(url=slip_url)
                await log_channel.send(embed=slip_embed)

            done_embed = discord.Embed(
                title="``✅`` เติมเงินผ่านธนาคารสำเร็จ!",
                description=(
                    f"``💰`` **จำนวนเงิน:** **``{amount:.2f} บาท``**\n"
                    f"``💳`` **ยอดคงเหลือ:** **``{user_data['point']:.2f} บาท``**\n"
                    f"``📅`` **วันที่ทำรายการ:** `{date_str}`"
                ),
                color=0x00FF00,
            )
            done_embed.set_image(url=IMG_BANNER)
            await interaction.followup.send(embed=done_embed, ephemeral=True)
        except Exception as error:
            print(f"[ERROR] ไม่สามารถส่งสลิปไปยังห้อง Log ได้: {error}")
            await interaction.followup.send(
                embed=discord.Embed(
                    title="``❌`` บันทึกข้อมูลไม่สำเร็จ",
                    description="เกิดข้อผิดพลาดในการบันทึกข้อมูล กรุณาลองใหม่อีกครั้ง",
                    color=0xFF0000,
                ),
                ephemeral=True,
            )


class ConfirmPurchaseView(discord.ui.View):
    def __init__(self, product_id: str, quantity: int):
        super().__init__(timeout=180)
        self.product_id = product_id
        self.quantity = quantity

    @discord.ui.button(label="『 ยืนยันซื้อเลย 』", style=discord.ButtonStyle.success, emoji="✅")
    async def confirm_buy(self, interaction: discord.Interaction, button: discord.ui.Button):
        for child in self.children:
            child.disabled = True
            if isinstance(child, discord.ui.Button) and child.label == "『 ยืนยันซื้อเลย 』":
                child.label = "กำลังดำเนินการสั่งซื้อ..."
                child.style = discord.ButtonStyle.secondary

        await interaction.response.edit_message(view=self)
        await asyncio.sleep(1.5)

        stock = await get_product_stock(self.product_id)
        user_balance = await get_user_money(interaction.user.id)
        price = float(stock.get("price", 0))
        total_price = price * self.quantity

        chances = stock.get("chances") or {}
        total_stock = sum(len(v) for v in chances.values())

        if total_stock < self.quantity:
            return await interaction.edit_original_response(
                embed=discord.Embed(
                    title="``❌`` สต็อกสินค้าไม่เพียงพอ!",
                    description=f"```สินค้าคงเหลือเพียง {total_stock} ชิ้น (คุณต้องการ {self.quantity} ชิ้น)```",
                    color=0xFF0000,
                ),
                view=None,
            )

        if user_balance < total_price:
            return await interaction.edit_original_response(
                embed=discord.Embed(
                    title="``❌`` ยอดเงินไม่พอ",
                    description=f"```ยอดเงินของคุณ: {user_balance:.2f} บาท\nราคารวมทั้งหมด: {total_price:.2f} บาท```",
                    color=0xFF0000,
                ),
                view=None,
            )

        purchased_items = []
        for _ in range(self.quantity):
            weighted_chances = []
            for chance_key, items_list in chances.items():
                if items_list:
                    weighted_chances.append((float(chance_key), chance_key, items_list))

            total_weight = sum(w[0] for w in weighted_chances)
            roll = random.random() * total_weight
            for chance_val, chance_key, items_list in weighted_chances:
                roll -= chance_val
                if roll <= 0:
                    idx = random.randrange(len(items_list))
                    picked = items_list.pop(idx)
                    purchased_items.append((picked, chance_val))
                    if not items_list:
                        del chances[chance_key]
                    break

        stock["chances"] = chances
        stock["sold"] = int(stock.get("sold", 0)) + self.quantity
        await save_product_stock(self.product_id, stock)

        user_data = await topup_system.load_user_data(interaction.user.id)
        user_data["point"] = float(user_data.get("point", 0)) - total_price
        await topup_system.save_user_data(interaction.user.id, user_data)

        categories = await load_categories()
        product_name = f"สินค้า ID: {self.product_id}"
        for cat in categories:
            for p in cat.get("products", []):
                if p.get("id") == self.product_id:
                    product_name = p.get("name", product_name)
                    break

        all_items_text = "\n".join(f"{i + 1}. {item}" for i, (item, _) in enumerate(purchased_items))
        await save_purchase_history(interaction.user.id, f"{product_name} (x{self.quantity})", all_items_text, total_price)

        try:
            display_items = all_items_text[:990] + "\n..." if len(all_items_text) > 1000 else all_items_text
            dm_embed = discord.Embed(
                title="``✅`` คุณได้รับสินค้าแล้ว!",
                description=(
                    f"``📦`` **สินค้า:** **``{product_name}``**\n"
                    f"``🔢`` **จำนวนที่ซื้อ:** **``{self.quantity} ชิ้น``**\n"
                    f"``💰`` **ราคารวมทั้งหมด:** **``{total_price:.2f} บาท``**"
                ),
                color=0x00FF00,
            )
            dm_embed.add_field(name="``✅`` **รายการสินค้าของคุณ:**", value=f"```{display_items}```", inline=False)
            dm_embed.set_image(url=IMG_BANNER)

            await interaction.user.send(embed=dm_embed)

            try:
                log_ch_id = int(bot_config.get("buyChannelId") or LOG_BUY_CHANNEL_ID)
                log_channel = interaction.client.get_channel(log_ch_id) or await interaction.client.fetch_channel(log_ch_id)
                if log_channel:
                    await Logger.send_product_purchase_log(
                        interaction.user, product_name, total_price, user_data["point"], log_channel, "🎮", self.quantity
                    )
            except Exception:
                pass

            await interaction.edit_original_response(
                embed=discord.Embed(
                    title="``✅`` ทำรายการสำเร็จ!",
                    description=(
                        f"```สั่งซื้อ {product_name} จำนวน {self.quantity} ชิ้น เรียบร้อยแล้ว!\n"
                        f"สินค้าได้ถูกส่งไปยัง DM ของคุณแล้ว!```"
                    ),
                    color=0x00FF00,
                ).set_image(url=IMG_BANNER),
                view=None,
            )
        except discord.Forbidden:
            await interaction.edit_original_response(
                embed=discord.Embed(
                    title="``❌`` ไม่สามารถส่ง DM ได้",
                    description="```กรุณาเปิด DM เพื่อรับสินค้า (ระบบหักเงินและบันทึกประวัติแล้ว ติดต่อแอดมินเพื่อขอรับสินค้า)```",
                    color=0xFF0000,
                ),
                view=None,
            )

    @discord.ui.button(label="ยกเลิก", style=discord.ButtonStyle.danger, emoji="❌")
    async def cancel_buy(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.edit_message(content="🔄 ปิดเมนูนี้แล้ว", embed=None, view=None)


class QuantityModal(discord.ui.Modal, title="🛒 ระบุจำนวนสินค้าที่ต้องการซื้อ"):
    def __init__(self, product_id: str, total_stock: int):
        super().__init__()
        self.product_id = product_id
        self.buy_quantity = discord.ui.TextInput(
            label=f"จำนวนที่ต้องการ (คงเหลือ {total_stock} ชิ้น)",
            placeholder="ใส่ตัวเลข เช่น 1, 2, 5",
            default="1",
            required=True,
            style=discord.TextStyle.short,
        )
        self.add_item(self.buy_quantity)

    async def on_submit(self, interaction: discord.Interaction):
        raw = self.buy_quantity.value.strip()
        if not raw.isdigit() or int(raw) <= 0:
            return await interaction.response.send_message(
                embed=discord.Embed(
                    title="``❌`` จำนวนไม่ถูกต้อง",
                    description="กรุณากรอกจำนวนเป็นตัวเลขจำนวนเต็มที่มากกว่า 0",
                    color=0xFF0000,
                ),
                ephemeral=True,
            )

        quantity = int(raw)
        stock = await get_product_stock(self.product_id)
        chances = stock.get("chances") or {}
        total_stock = sum(len(v) for v in chances.values())

        if quantity > total_stock:
            return await interaction.response.send_message(
                embed=discord.Embed(
                    title="``❌`` สินค้าในสต็อกไม่พอ",
                    description=f"```คุณต้องการซื้อ: {quantity} ชิ้น\nสินค้าคงเหลือในสต็อก: {total_stock} ชิ้น```",
                    color=0xFF0000,
                ),
                ephemeral=True,
            )

        price = float(stock.get("price", 0))
        total_price = price * quantity
        user_balance = await get_user_money(interaction.user.id)

        if user_balance < total_price:
            return await interaction.response.send_message(
                embed=discord.Embed(
                    title="``❌`` ยอดเงินคงเหลือไม่เพียงพอ",
                    description=(
                        f"```ini\n"
                        f"[ ยอดเงินของคุณ ]: {user_balance:.2f} บาท\n"
                        f"[ ราคารวมทั้งหมด ({quantity} ชิ้น) ]: {total_price:.2f} บาท\n"
                        f"[ ขาดอีก ]: {(total_price - user_balance):.2f} บาท\n"
                        f"```"
                    ),
                    color=0xFF0000,
                ),
                ephemeral=True,
            )

        categories = await load_categories()
        product_name = f"สินค้า ID: {self.product_id}"
        for cat in categories:
            for p in cat.get("products", []):
                if p.get("id") == self.product_id:
                    product_name = p.get("name", product_name)
                    break

        summary_embed = discord.Embed(
            description=(
                f"### 📦 **{product_name}**\n"
                f"```ini\n"
                f"[ ราคาต่อชิ้น ]: {price:.2f} บาท\n"
                f"[ จำนวนที่ซื้อ ]: {quantity} ชิ้น\n"
                f"[ รวมยอดราคาทั้งหมด ]: {total_price:.2f} บาท\n"
                f"[ ยอดเงินคงเหลือหลังซื้อ ]: {(user_balance - total_price):.2f} บาท\n"
                f"```"
            ),
            color=0xF1C40F,
        )
        summary_embed.set_author(name="🧾 | สรุปรายการสั่งซื้อสินค้า", icon_url=interaction.user.display_avatar.url)
        summary_embed.set_image(url=IMG_BANNER)

        await interaction.response.send_message(
            embed=summary_embed,
            view=ConfirmPurchaseView(self.product_id, quantity),
            ephemeral=True,
        )


class ProductDetailView(discord.ui.View):
    def __init__(self, product_id: str):
        super().__init__(timeout=180)
        self.product_id = product_id

    @discord.ui.button(label="『 ยืนยันสั่งซื้อ 』", style=discord.ButtonStyle.success, emoji="🎁")
    async def confirm_purchase(self, interaction: discord.Interaction, button: discord.ui.Button):
        stock = await get_product_stock(self.product_id)
        chances = stock.get("chances") or {}
        total_stock = sum(len(v) for v in chances.values())

        if total_stock <= 0:
            return await interaction.response.send_message(
                embed=discord.Embed(
                    title="``❌`` สินค้าหมดสต๊อก!",
                    description="```สินค้าหมดแล้ว กรุณารอแอดมินเติมสต๊อก```",
                    color=0xFF0000,
                ),
                ephemeral=True,
            )

        await interaction.response.send_modal(QuantityModal(self.product_id, total_stock))


class ProductSelectView(discord.ui.View):
    def __init__(self, options: list[discord.SelectOption]):
        super().__init__(timeout=180)
        select = discord.ui.Select(placeholder="|︲🛒 เลือกสินค้าในหมวดหมู่︲|", options=options[:25])
        select.callback = self.on_select
        self.add_item(select)

    async def on_select(self, interaction: discord.Interaction):
        product_id = interaction.data["values"][0].replace("product_", "", 1)
        categories = await load_categories()
        product = None
        for cat in categories:
            for p in cat.get("products", []):
                if p.get("id") == product_id:
                    product = p
                    break
            if product:
                break

        stock = await get_product_stock(product_id)
        chances = stock.get("chances") or {}
        total_stock = sum(len(v) for v in chances.values())
        price = stock.get("price", 0)
        sold = stock.get("sold", 0)

        p_name = product.get("name", product_id) if product else product_id
        p_desc = product.get("description", "-") if product else "-"

        embed = discord.Embed(
            description=(
                f"### 📦 **{p_name}**\n"
                f"```ini\n"
                f"[ รายละเอียด ]: {p_desc}\n"
                f"[ ราคา ]: {price} บาท\n"
                f"[ สินค้าคงเหลือ ]: {total_stock} ชิ้น\n"
                f"[ ขายแล้ว ]: {sold} ชิ้น\n"
                f"```"
            ),
            color=0x0099FF,
        )
        embed.set_author(name=f"🛒 | รายละเอียดสินค้า: {p_name}", icon_url=interaction.user.display_avatar.url)
        embed.set_image(url=IMG_BANNER)
        embed.set_thumbnail(url=interaction.user.display_avatar.url)

        await interaction.response.send_message(embed=embed, view=ProductDetailView(product_id), ephemeral=True)


class BankQrView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=180)

    @discord.ui.button(label="📷 แนบสลิปการโอน", style=discord.ButtonStyle.success)
    async def open_slip_modal(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(BankSlipModal())


class TopupMethodView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=180)
        select = discord.ui.Select(
            placeholder="|︲💰 เลือกวิธีการเติมเงิน︲|",
            options=[
                discord.SelectOption(
                    label="เติมเงินด้วยซองอั่งเปา TrueMoney",
                    description="เติมเงินผ่านลิงค์ซองอั่งเปา",
                    value="truemoney_envelope",
                    emoji="🧧",
                ),
                discord.SelectOption(
                    label="เติมเงินผ่านธนาคาร (PromptPay QR)",
                    description="สแกน QR Code เพื่อเติมเงิน",
                    value="bank_qr",
                    emoji="💳",
                ),
                discord.SelectOption(
                    label="ล้างตัวเลือกใหม่",
                    value="refresh_menu",
                    emoji="🔄",
                ),
            ],
        )
        select.callback = self.on_select
        self.add_item(select)

    async def on_select(self, interaction: discord.Interaction):
        val = interaction.data["values"][0]
        if val == "refresh_menu":
            embed = discord.Embed(title="``💰`` เติมเงินเข้าสู่ระบบ", color=0x0099FF)
            embed.set_image(url=IMG_BANNER)
            await interaction.response.edit_message(embed=embed, view=TopupMethodView())
        elif val == "truemoney_envelope":
            await interaction.response.send_modal(TrueMoneyModal())
        elif val == "bank_qr":
            embed = discord.Embed(
                title="``💳`` QR Code สำหรับเติมเงินผ่านธนาคาร",
                description=(
                    f"```ini\n"
                    f"[ บัญชีรับเงิน ]: {bot_config['bankPromptPay']}\n"
                    f"[ ชื่อบัญชี ]: {bot_config['bankAccountName']}\n"
                    f"```\n"
                    f"**📌 ขั้นตอนการเติมเงิน:**\n"
                    f"1. สแกน QR Code หรือโอนเงินเข้าบัญชีด้านบน\n"
                    f'2. กดปุ่ม **"📷 แนบสลิปการโอน"** ด้านล่างเพื่อกรอกยอดและแนบสลิป'
                ),
                color=0x00FF00,
            )
            embed.set_image(url=bot_config["bankQrUrl"])
            await interaction.response.send_message(embed=embed, view=BankQrView(), ephemeral=True)


async def build_shop_message():
    embed = discord.Embed(
        title="🎮 บริการขายไก่ตันทุกแมพ 🎮",
        description=(
            "เลือกหมวดหมู่สินค้าจากรายการด้านล่าง แล้วเลือกสินค้าที่ต้องการ\n"
            "เริ่มต้นเพียง 10 บาท ระบบอัตโนมัติ 24 ชั่วโมง\n\n"
            "การดูแลจากร้าน : ซื้อไปแล้วมีปัญหาสามารถเปิด TICKET เพื่อให้ทีมงานดูแล (ห้ามกดเล่น)"
        ),
        color=0x3498DB,
    )
    embed.set_image(url=SHOP_MAIN_BANNER)
    embed.set_footer(text="บริการขายของราคาถูก • By SMID SHOP")

    categories = await load_categories()
    options = []
    seen_ids = set()

    for cat in categories:
        cid = cat.get("id")
        if not cid or cid in seen_ids:
            continue
        seen_ids.add(cid)
        options.append(
            discord.SelectOption(
                label=cat.get("name", cid)[:100],
                description=(cat.get("description") or "คลิกเพื่อดูสินค้าในหมวดหมู่นี้")[:100],
                value=f"category_{cid}",
                emoji=parse_partial_emoji(cat.get("emoji"), "📁"),
            )
        )

    options.append(discord.SelectOption(label="ล้างตัวเลือกใหม่", value="refresh_menu", emoji="🔄"))

    view = MainShopView(options[:25])
    return embed, view


class MainShopView(discord.ui.View):
    def __init__(self, category_options: list[discord.SelectOption]):
        super().__init__(timeout=None)
        self.category_select = discord.ui.Select(
            placeholder="|︲📁 เลือกหมวดหมู่สินค้าที่คุณต้องการ︲|",
            options=category_options,
            custom_id="shop_category_select",
        )
        self.category_select.callback = self.on_category_select
        self.add_item(self.category_select)

    async def on_category_select(self, interaction: discord.Interaction):
        val = interaction.data["values"][0]
        if val == "refresh_menu":
            embed, view = await build_shop_message()
            return await interaction.response.edit_message(embed=embed, view=view)

        cat_id = val.replace("category_", "", 1)
        categories = await load_categories()
        category = next((c for c in categories if c.get("id") == cat_id), None)

        if not category:
            return await interaction.response.send_message(
                embed=discord.Embed(title="``❌`` ไม่พบหมวดหมู่นี้", color=0xFF0000),
                ephemeral=True,
            )

        products = category.get("products") or []
        if not products:
            return await interaction.response.send_message(
                embed=discord.Embed(
                    title="``⚠️`` หมวดหมู่นี้ยังไม่มีสินค้า",
                    description="กรุณารอแอดมินเพิ่มสินค้าในหมวดหมู่นี้ครับ",
                    color=0xFFA500,
                ),
                ephemeral=True,
            )

        prod_options = []
        seen_pids = set()
        for p in products:
            pid = p.get("id")
            if not pid or pid in seen_pids:
                continue
            seen_pids.add(pid)
            stock = await get_product_stock(pid)
            chances = stock.get("chances") or {}
            total_stock = sum(len(v) for v in chances.values())
            prod_options.append(
                discord.SelectOption(
                    label=p.get("name", pid)[:100],
                    description=f"💰 ราคา {stock.get('price', 0)} บาท | 📦 เหลือ {total_stock} ชิ้น"[:100],
                    value=f"product_{pid}",
                    emoji="🛒",
                )
            )

        cat_embed = discord.Embed(
            title=f"{category.get('emoji') or '📁'} {category.get('name', cat_id)}",
            description=f"```{category.get('description') or 'เลือกสินค้าที่คุณต้องการด้านล่างได้เลยครับ'}```",
            color=0x0099FF,
        )
        cat_embed.set_image(url=IMG_BANNER)

        await interaction.response.send_message(embed=cat_embed, view=ProductSelectView(prod_options), ephemeral=True)

    @discord.ui.button(
        label="『 เติมเงินเข้าสู่ระบบ 』",
        style=discord.ButtonStyle.success,
        emoji="💰",
        custom_id="topup_money",
        row=1,
    )
    async def topup_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        embed = discord.Embed(title="``💰`` เติมเงินเข้าสู่ระบบ", color=0x0099FF)
        embed.set_image(url=IMG_BANNER)
        await interaction.response.send_message(embed=embed, view=TopupMethodView(), ephemeral=True)

    @discord.ui.button(
        label="『 เช็คยอดเงินคงเหลือ 』",
        style=discord.ButtonStyle.primary,
        emoji="🔍",
        custom_id="check_balance",
        row=1,
    )
    async def check_balance_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        balance = await get_user_money(interaction.user.id)
        await interaction.response.send_message(
            embed=discord.Embed(title="``💳`` กำลังเช็คยอดเงิน...", color=0x0099FF),
            ephemeral=True,
        )
        await asyncio.sleep(1.0)
        embed = discord.Embed(
            description=f"```ยอดเงินคงเหลือ: {balance:.2f} THB```",
            color=0x0099FF,
        )
        embed.set_author(
            name=f"{interaction.user.name.upper()} - เช็คยอดเงิน",
            icon_url=interaction.user.display_avatar.url,
        )
        embed.set_thumbnail(url=interaction.user.display_avatar.url)
        embed.set_image(url=IMG_BANNER)
        await interaction.edit_original_response(embed=embed)

    @discord.ui.button(
        label="🔄 รีเฟรชเมนู",
        style=discord.ButtonStyle.secondary,
        custom_id="refresh_main_menu",
        row=1,
    )
    async def refresh_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        embed, view = await build_shop_message()
        await interaction.response.edit_message(embed=embed, view=view)


# ==========================================
# 🤖 BOT SETUP & SLASH COMMANDS
# ==========================================
class ShopBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        intents.message_content = True
        super().__init__(command_prefix="!", intents=intents)

    async def setup_hook(self):
        await init_bot_config()
        _, view = await build_shop_message()
        self.add_view(view)
        guild = discord.Object(id=GUILD_ID)
        self.tree.copy_global_to(guild=guild)
        await self.tree.sync(guild=guild)
        print("[SUCCESS] ✅ ลงทะเบียนคำสั่งใหม่เรียบร้อย!")


bot = ShopBot()


async def is_owner_interaction(interaction: discord.Interaction) -> bool:
    if interaction.user.id not in OWNER_IDS:
        await interaction.response.send_message(
            embed=discord.Embed(
                title="``❌`` ไม่มีสิทธิ์ใช้งาน",
                description="เฉพาะเจ้าของร้านหรือแอดมินหลักเท่านั้น",
                color=0xFF0000,
            ),
            ephemeral=True,
        )
        return False
    return True


async def category_autocomplete(interaction: discord.Interaction, current: str):
    categories = await load_categories()
    q = current.lower()
    matched = [
        app_commands.Choice(name=f"{c.get('name')} (ID: {c.get('id')})"[:100], value=c.get("id"))
        for c in categories
        if q in str(c.get("name", "")).lower() or q in str(c.get("id", "")).lower()
    ]
    return matched[:25]


async def product_autocomplete(interaction: discord.Interaction, current: str):
    categories = await load_categories()
    q = current.lower()
    choices = []
    for cat in categories:
        for p in cat.get("products", []):
            label = f"[{cat.get('name')}] {p.get('name')} (ID: {p.get('id')})"
            pid = str(p.get("id", ""))
            if q in label.lower() or q in pid.lower():
                choices.append(app_commands.Choice(name=label[:100], value=pid))
    return choices[:25]


@bot.event
async def on_ready():
    print(f"[STATUS] ✅ บอทพร้อมทำงานแล้ว: {bot.user}")


@bot.tree.command(name="เช็คยอดเงิน", description="[ 🔍 ตรวจสอบยอดเงินคงเหลือของผู้ใช้ ]")
@app_commands.describe(ผู้ใช้="เลือกผู้ใช้ที่ต้องการตรวจสอบ (เว้นว่างเพื่อเช็คของตัวเอง)")
async def check_balance_cmd(interaction: discord.Interaction, ผู้ใช้: Optional[discord.User] = None):
    target = ผู้ใช้ or interaction.user
    if target.id != interaction.user.id and interaction.user.id not in OWNER_IDS:
        return await interaction.response.send_message(
            embed=discord.Embed(
                title="``❌`` ไม่มีสิทธิ์ใช้งาน",
                description="คุณสามารถเช็คยอดเงินของตัวเองเท่านั้น",
                color=0xFF0000,
            ),
            ephemeral=True,
        )
    balance = await get_user_money(target.id)
    embed = discord.Embed(description=f"```ยอดเงินคงเหลือ: {balance:.2f} THB```", color=0x0099FF)
    embed.set_author(name=f"{target.name.upper()} - ยอดเงินคงเหลือ", icon_url=target.display_avatar.url)
    embed.set_thumbnail(url=target.display_avatar.url)
    await interaction.response.send_message(embed=embed, ephemeral=True)


@bot.tree.command(name="ติดตั้งเมนูขายไอดี", description="[ 🌿 ส่งเมนูร้านค้าและระบบเติมเงินไปยังห้องที่เลือก ]")
@app_commands.describe(channel="เลือกช่องที่ต้องการส่งเมนู")
async def install_shop_cmd(interaction: discord.Interaction, channel: discord.TextChannel):
    if not await is_owner_interaction(interaction):
        return
    await interaction.response.defer(ephemeral=True)
    embed, view = await build_shop_message()
    await channel.send(embed=embed, view=view)
    await interaction.followup.send(
        embed=discord.Embed(title="``✅`` ติดตั้งเมนูร้านค้าสำเร็จ", color=0x00FF00),
        ephemeral=True,
    )


@bot.tree.command(name="ตั้งค่าห้องแจ้งเตือนสต็อก", description="[ 📢 เลือกห้องและยศแท็กแจ้งเตือนเมื่อแอดมินเติมสต็อกสินค้า ]")
@app_commands.describe(
    channel="เลือกห้องที่จะให้บอทแจ้งเตือนเติมสต็อก",
    ยศแท็กแจ้งเตือน="เลือกยศที่จะให้บอทแท็กเวลาเติมสต็อก (เว้นว่างถ้าไม่แท็กยศ)",
)
async def set_restock_channel_cmd(
    interaction: discord.Interaction,
    channel: discord.TextChannel,
    ยศแท็กแจ้งเตือน: Optional[discord.Role] = None,
):
    if not await is_owner_interaction(interaction):
        return
    bot_config["restockChannelId"] = str(channel.id)
    bot_config["restockRoleId"] = str(ยศแท็กแจ้งเตือน.id) if ยศแท็กแจ้งเตือน else None
    await save_json(CONFIG_FILE_PATH, bot_config)
    role_text = ยศแท็กแจ้งเตือน.mention if ยศแท็กแจ้งเตือน else "`ไม่แท็กยศ`"

    await interaction.response.send_message(
        embed=discord.Embed(
            title="``✅`` ตั้งค่าห้องแจ้งเตือนเติมสต็อกสำเร็จ",
            description=f"📢 **ห้องแจ้งเตือน:** {channel.mention}\n🏷️ **ยศที่จะแท็กแจ้งเตือน:** {role_text}",
            color=0x00FF00,
        ),
        ephemeral=True,
    )


@bot.tree.command(name="ตั้งค่าห้องแจ้งเตือนเติมเงิน", description="[ 💰 เลือกห้องสำหรับส่งแจ้งเตือนเมื่อมีลูกค้าเติมเงิน ]")
@app_commands.describe(channel="เลือกห้องที่จะให้บอทแจ้งเตือนเติมเงิน")
async def set_topup_channel_cmd(interaction: discord.Interaction, channel: discord.TextChannel):
    if not await is_owner_interaction(interaction):
        return
    bot_config["topupChannelId"] = str(channel.id)
    await save_json(CONFIG_FILE_PATH, bot_config)
    await interaction.response.send_message(
        embed=discord.Embed(
            title="``✅`` ตั้งค่าห้องแจ้งเตือนเติมเงินสำเร็จ",
            description=f"💰 **ห้องแจ้งเตือนเติมเงิน:** {channel.mention}",
            color=0x00FF00,
        ),
        ephemeral=True,
    )


@bot.tree.command(name="ตั้งค่าห้องแจ้งเตือนซื้อของ", description="[ 🛒 เลือกห้องสำหรับส่งแจ้งเตือนเมื่อมีลูกค้าซื้อสินค้า ]")
@app_commands.describe(channel="เลือกห้องที่จะให้บอทแจ้งเตือนซื้อของ")
async def set_buy_channel_cmd(interaction: discord.Interaction, channel: discord.TextChannel):
    if not await is_owner_interaction(interaction):
        return
    bot_config["buyChannelId"] = str(channel.id)
    await save_json(CONFIG_FILE_PATH, bot_config)
    await interaction.response.send_message(
        embed=discord.Embed(
            title="``✅`` ตั้งค่าห้องแจ้งเตือนซื้อของสำเร็จ",
            description=f"🛒 **ห้องแจ้งเตือนซื้อของ:** {channel.mention}",
            color=0x00FF00,
        ),
        ephemeral=True,
    )


@bot.tree.command(name="เพิ่มหมวดหมู่", description="[ 📁 สร้างหมวดหมู่สินค้าใหม่ ]")
@app_commands.describe(
    รหัสหมวดหมู่="รหัสภาษาอังกฤษ เช่น cat_game",
    ชื่อหมวดหมู่="ชื่อหมวดหมู่ที่แสดงในเมนู",
    รายละเอียด="คำอธิบายหมวดหมู่",
    อิโมจิ="อิโมจิของหมวดหมู่ (ไม่ใส่ได้)",
)
async def add_category_cmd(
    interaction: discord.Interaction,
    รหัสหมวดหมู่: str,
    ชื่อหมวดหมู่: str,
    รายละเอียด: str,
    อิโมจิ: Optional[str] = None,
):
    if not await is_owner_interaction(interaction):
        return
    categories = await load_categories()
    if any(c.get("id") == รหัสหมวดหมู่ for c in categories):
        return await interaction.response.send_message(
            embed=discord.Embed(title="``❌`` รหัสหมวดหมู่นี้ซ้ำในระบบ", color=0xFF0000),
            ephemeral=True,
        )
    categories.append(
        {
            "id": รหัสหมวดหมู่,
            "name": ชื่อหมวดหมู่,
            "description": รายละเอียด,
            "emoji": อิโมจิ or "📁",
            "products": [],
        }
    )
    await save_categories(categories)
    await interaction.response.send_message(
        embed=discord.Embed(
            title="``✅`` เพิ่มหมวดหมู่สำเร็จ",
            description=f"รหัส: `{รหัสหมวดหมู่}`\nชื่อหมวดหมู่: **{ชื่อหมวดหมู่}**",
            color=0x00FF00,
        ),
        ephemeral=True,
    )


@bot.tree.command(name="แก้ไขหมวดหมู่", description="[ ✏️ แก้ไขข้อมูลหมวดหมู่สินค้า ]")
@app_commands.autocomplete(รหัสหมวดหมู่=category_autocomplete)
@app_commands.describe(
    รหัสหมวดหมู่="เลือกหมวดหมู่ที่ต้องการแก้ไข",
    ชื่อใหม่="ชื่อหมวดหมู่ใหม่ (เว้นว่างถ้าไม่เปลี่ยน)",
    รายละเอียดใหม่="รายละเอียดใหม่ (เว้นว่างถ้าไม่เปลี่ยน)",
    อิโมจิใหม่="อิโมจิใหม่ (เว้นว่างถ้าไม่เปลี่ยน)",
)
async def edit_category_cmd(
    interaction: discord.Interaction,
    รหัสหมวดหมู่: str,
    ชื่อใหม่: Optional[str] = None,
    รายละเอียดใหม่: Optional[str] = None,
    อิโมจิใหม่: Optional[str] = None,
):
    if not await is_owner_interaction(interaction):
        return
    categories = await load_categories()
    cat = next((c for c in categories if c.get("id") == รหัสหมวดหมู่), None)
    if not cat:
        return await interaction.response.send_message(
            embed=discord.Embed(title="``❌`` ไม่พบหมวดหมู่นี้", color=0xFF0000),
            ephemeral=True,
        )
    if ชื่อใหม่:
        cat["name"] = ชื่อใหม่
    if รายละเอียดใหม่:
        cat["description"] = รายละเอียดใหม่
    if อิโมจิใหม่:
        cat["emoji"] = อิโมจิใหม่

    await save_categories(categories)
    await interaction.response.send_message(
        embed=discord.Embed(
            title="``✅`` แก้ไขหมวดหมู่สำเร็จ",
            description=f"หมวดหมู่: **{cat['name']}** (`{cat['id']}`)",
            color=0x00FF00,
        ),
        ephemeral=True,
    )


@bot.tree.command(name="ลบหมวดหมู่", description="[ 🗑️ ลบหมวดหมู่สินค้าออกจากระบบ ]")
@app_commands.autocomplete(รหัสหมวดหมู่=category_autocomplete)
@app_commands.describe(รหัสหมวดหมู่="เลือกหมวดหมู่ที่ต้องการลบ")
async def delete_category_cmd(interaction: discord.Interaction, รหัสหมวดหมู่: str):
    if not await is_owner_interaction(interaction):
        return
    categories = await load_categories()
    idx = next((i for i, c in enumerate(categories) if c.get("id") == รหัสหมวดหมู่), -1)
    if idx == -1:
        return await interaction.response.send_message(
            embed=discord.Embed(title="``❌`` ไม่พบหมวดหมู่นี้", color=0xFF0000),
            ephemeral=True,
        )
    removed = categories.pop(idx)
    await save_categories(categories)
    await interaction.response.send_message(
        embed=discord.Embed(
            title="``✅`` ลบหมวดหมู่สำเร็จ",
            description=f"ลบหมวดหมู่: **{removed.get('name')}**",
            color=0x00FF00,
        ),
        ephemeral=True,
    )


@bot.tree.command(name="เพิ่มสินค้า", description="[ 📦 เพิ่มรายการสินค้าใหม่เข้าหมวดหมู่ ]")
@app_commands.autocomplete(รหัสหมวดหมู่=category_autocomplete)
@app_commands.describe(
    รหัสหมวดหมู่="เลือกหมวดหมู่ที่จะวางสินค้า",
    รหัสสินค้า="ตั้งรหัสสินค้า เช่น 7, 8, item_vip",
    ชื่อสินค้า="ชื่อสินค้าที่แสดงให้ลูกค้าเห็น",
    รายละเอียด="รายละเอียดของสินค้า",
    ราคา="ราคาสินค้า (บาท)",
)
async def add_product_cmd(
    interaction: discord.Interaction,
    รหัสหมวดหมู่: str,
    รหัสสินค้า: str,
    ชื่อสินค้า: str,
    รายละเอียด: str,
    ราคา: float,
):
    if not await is_owner_interaction(interaction):
        return
    categories = await load_categories()
    category = next((c for c in categories if c.get("id") == รหัสหมวดหมู่), None)
    if not category:
        return await interaction.response.send_message(
            embed=discord.Embed(title="``❌`` ไม่พบหมวดหมู่นี้", color=0xFF0000),
            ephemeral=True,
        )
    if any(p.get("id") == รหัสสินค้า for c in categories for p in c.get("products", [])):
        return await interaction.response.send_message(
            embed=discord.Embed(title="``❌`` รหัสสินค้านี้ซ้ำในระบบ", color=0xFF0000),
            ephemeral=True,
        )

    category.setdefault("products", []).append(
        {"id": รหัสสินค้า, "name": ชื่อสินค้า, "description": รายละเอียด, "price": ราคา}
    )
    await save_categories(categories)

    stock = await get_product_stock(รหัสสินค้า)
    stock["price"] = ราคา
    await save_product_stock(รหัสสินค้า, stock)

    await interaction.response.send_message(
        embed=discord.Embed(
            title="``✅`` เพิ่มสินค้าสำเร็จ",
            description=f"หมวดหมู่: **{category['name']}**\nสินค้า: **{ชื่อสินค้า}** (`{รหัสสินค้า}`)\nราคา: `{ราคา} บาท`",
            color=0x00FF00,
        ),
        ephemeral=True,
    )


@bot.tree.command(name="แก้ไขสินค้า", description="[ ✏️ แก้ไขชื่อหรือรายละเอียดสินค้า ]")
@app_commands.autocomplete(รหัสสินค้า=product_autocomplete)
@app_commands.describe(
    รหัสสินค้า="เลือกสินค้าที่ต้องการแก้ไข",
    ชื่อใหม่="ชื่อสินค้าใหม่ (เว้นว่างถ้าไม่เปลี่ยน)",
    รายละเอียดใหม่="รายละเอียดใหม่ (เว้นว่างถ้าไม่เปลี่ยน)",
)
async def edit_product_cmd(
    interaction: discord.Interaction,
    รหัสสินค้า: str,
    ชื่อใหม่: Optional[str] = None,
    รายละเอียดใหม่: Optional[str] = None,
):
    if not await is_owner_interaction(interaction):
        return
    categories = await load_categories()
    product = None
    for cat in categories:
        for p in cat.get("products", []):
            if p.get("id") == รหัสสินค้า:
                product = p
                break
        if product:
            break

    if not product:
        return await interaction.response.send_message(
            embed=discord.Embed(title="``❌`` ไม่พบสินค้านี้", color=0xFF0000),
            ephemeral=True,
        )

    if ชื่อใหม่:
        product["name"] = ชื่อใหม่
    if รายละเอียดใหม่:
        product["description"] = รายละเอียดใหม่

    await save_categories(categories)
    await interaction.response.send_message(
        embed=discord.Embed(
            title="``✅`` แก้ไขสินค้าสำเร็จ",
            description=f"สินค้า: **{product['name']}** (`{product['id']}`)",
            color=0x00FF00,
        ),
        ephemeral=True,
    )


@bot.tree.command(name="ลบสินค้า", description="[ 🗑️ ลบสินค้าออกจากระบบ ]")
@app_commands.autocomplete(รหัสสินค้า=product_autocomplete)
@app_commands.describe(รหัสสินค้า="เลือกสินค้าที่ต้องการลบ")
async def delete_product_cmd(interaction: discord.Interaction, รหัสสินค้า: str):
    if not await is_owner_interaction(interaction):
        return
    categories = await load_categories()
    removed_name = ""
    found = False
    for cat in categories:
        prods = cat.get("products", [])
        for i, p in enumerate(prods):
            if p.get("id") == รหัสสินค้า:
                removed_name = p.get("name", "")
                prods.pop(i)
                found = True
                break
        if found:
            break

    if not found:
        return await interaction.response.send_message(
            embed=discord.Embed(title="``❌`` ไม่พบสินค้านี้", color=0xFF0000),
            ephemeral=True,
        )

    await save_categories(categories)
    try:
        os.remove(f"./products/stock/product{รหัสสินค้า}.json")
    except OSError:
        pass

    await interaction.response.send_message(
        embed=discord.Embed(
            title="``✅`` ลบสินค้าสำเร็จ",
            description=f"ลบสินค้า: **{removed_name}** (`{รหัสสินค้า}`)",
            color=0x00FF00,
        ),
        ephemeral=True,
    )


@bot.tree.command(name="ตั้งราคา", description="[ 💵 ตั้งหรือแก้ไขราคาสินค้าทันที ]")
@app_commands.autocomplete(รหัสสินค้า=product_autocomplete)
@app_commands.describe(รหัสสินค้า="เลือกสินค้าที่ต้องการตั้งราคา", ราคาใหม่="ราคาใหม่ (บาท)")
async def set_price_cmd(interaction: discord.Interaction, รหัสสินค้า: str, ราคาใหม่: float):
    if not await is_owner_interaction(interaction):
        return
    stock = await get_product_stock(รหัสสินค้า)
    stock["price"] = ราคาใหม่
    await save_product_stock(รหัสสินค้า, stock)

    categories = await load_categories()
    prod_name = รหัสสินค้า
    for cat in categories:
        for p in cat.get("products", []):
            if p.get("id") == รหัสสินค้า:
                p["price"] = ราคาใหม่
                prod_name = p.get("name", prod_name)
                break
    await save_categories(categories)

    await interaction.response.send_message(
        embed=discord.Embed(
            title="``✅`` ตั้งราคาสินค้าสำเร็จ",
            description=f"สินค้า: **{prod_name}** (`{รหัสสินค้า}`)\nราคาใหม่: `{ราคาใหม่} บาท`",
            color=0x00FF00,
        ),
        ephemeral=True,
    )


@bot.tree.command(name="ลบราคา", description="[ 🗑️ รีเซ็ตราคาสินค้าเป็น 0 บาท ]")
@app_commands.autocomplete(รหัสสินค้า=product_autocomplete)
@app_commands.describe(รหัสสินค้า="เลือกสินค้าที่ต้องการรีเซ็ตราคา")
async def reset_price_cmd(interaction: discord.Interaction, รหัสสินค้า: str):
    if not await is_owner_interaction(interaction):
        return
    stock = await get_product_stock(รหัสสินค้า)
    stock["price"] = 0
    await save_product_stock(รหัสสินค้า, stock)

    categories = await load_categories()
    prod_name = รหัสสินค้า
    for cat in categories:
        for p in cat.get("products", []):
            if p.get("id") == รหัสสินค้า:
                p["price"] = 0
                prod_name = p.get("name", prod_name)
                break
    await save_categories(categories)

    await interaction.response.send_message(
        embed=discord.Embed(
            title="``✅`` รีเซ็ตราคาเป็น 0 บาทสำเร็จ",
            description=f"สินค้า: **{prod_name}** (`{รหัสสินค้า}`)",
            color=0x00FF00,
        ),
        ephemeral=True,
    )


@bot.tree.command(name="เพิ่มสต็อก", description="[ 📥 เพิ่มสต็อกสินค้าเข้าสู่ระบบ ]")
@app_commands.autocomplete(รหัสสินค้า=product_autocomplete)
@app_commands.describe(
    รหัสสินค้า="เลือกสินค้าที่ต้องการเพิ่มสต็อก",
    โอกาส_เปอร์เซ็นต์="โอกาสสุ่มได้ เช่น 100 หรือ 50",
    จำนวน="จำนวนชิ้น",
    รายการสินค้า="ใส่ไอดี/โค้ด (คั่นด้วย | หากมีหลายชิ้น)",
    แจ้งเตือน="ส่งแจ้งเตือนเข้าห้องประกาศสต็อกหรือไม่ (ค่าเริ่มต้น: แจ้งเตือน)",
)
async def add_stock_cmd(
    interaction: discord.Interaction,
    รหัสสินค้า: str,
    โอกาส_เปอร์เซ็นต์: float,
    จำนวน: int,
    รายการสินค้า: str,
    แจ้งเตือน: Optional[bool] = True,
):
    if not await is_owner_interaction(interaction):
        return

    items = [x.strip() for x in รายการสินค้า.split("|") if x.strip()]
    if len(items) == 1 and จำนวน > 1:
        items = [items[0] for _ in range(จำนวน)]

    if not items:
        return await interaction.response.send_message(
            embed=discord.Embed(title="``❌`` รายการสินค้าไม่ถูกต้อง", color=0xFF0000),
            ephemeral=True,
        )

    stock = await get_product_stock(รหัสสินค้า)
    chances = stock.setdefault("chances", {})
    chance_key = str(โอกาส_เปอร์เซ็นต์)
    chances.setdefault(chance_key, []).extend(items)
    await save_product_stock(รหัสสินค้า, stock)

    total_stock = sum(len(v) for v in chances.values())

    categories = await load_categories()
    product_name = f"สินค้า ID: {รหัสสินค้า}"
    category_name = "-"
    for cat in categories:
        for p in cat.get("products", []):
            if p.get("id") == รหัสสินค้า:
                product_name = p.get("name", product_name)
                category_name = cat.get("name", category_name)
                break

    notify_status_text = ""
    if แจ้งเตือน:
        try:
            target_ch_id = int(bot_config.get("restockChannelId") or LOG_RESTOCK_CHANNEL_ID)
            restock_ch = bot.get_channel(target_ch_id) or await bot.fetch_channel(target_ch_id)
            if restock_ch:
                restock_embed = discord.Embed(
                    title="📦 แจ้งเตือนเติมสต็อกสินค้าเข้าสู่ระบบ!",
                    description=(
                        f"```ini\n"
                        f"[ หมวดหมู่ ]: {category_name}\n"
                        f"[ ชื่อสินค้า ]: {product_name}\n"
                        f"[ จำนวนที่เติม ]: +{len(items)} ชิ้น\n"
                        f"[ สต็อกคงเหลือทั้งหมด ]: {total_stock} ชิ้น\n"
                        f"[ ราคา ]: {stock.get('price', 0)} บาท\n"
                        f"```\n"
                        f"👤 **เติมโดยแอดมิน:** {interaction.user.mention}\n"
                        f"📅 **เวลา:** `{format_thai_datetime()}`"
                    ),
                    color=0x2ECC71,
                )
                if interaction.guild and interaction.guild.icon:
                    restock_embed.set_thumbnail(url=interaction.guild.icon.url)
                restock_embed.set_image(url=IMG_BANNER)

                role_id = bot_config.get("restockRoleId")
                mention_content = f"<@&{role_id}>" if role_id else None
                allowed = discord.AllowedMentions(roles=[discord.Object(id=int(role_id))]) if role_id else discord.AllowedMentions.none()

                await restock_ch.send(content=mention_content, embed=restock_embed, allowed_mentions=allowed)
                notify_status_text = f"\n📢 แจ้งเตือนไปยังห้อง <#{restock_ch.id}> เรียบร้อยแล้ว"
        except Exception as err:
            print(f"[ERROR] ส่งแจ้งเตือนเติมสต็อกไม่สำเร็จ: {err}")
            notify_status_text = "\n⚠️ ไม่สามารถส่งแจ้งเตือนไปยังห้องได้ (ตรวจสอบสิทธิ์บอทหรือ ID ห้อง)"

    await interaction.response.send_message(
        embed=discord.Embed(
            title="``✅`` เพิ่มสต็อกสินค้าสำเร็จ",
            description=(
                f"สินค้า: **{product_name}** (`{รหัสสินค้า}`)\n"
                f"โอกาส: `{โอกาส_เปอร์เซ็นต์}%`\n"
                f"เพิ่มสต็อกจำนวน: `{len(items)} ชิ้น`\n"
                f"คงเหลือทั้งหมด: `{total_stock} ชิ้น`{notify_status_text}"
            ),
            color=0x00FF00,
        ),
        ephemeral=True,
    )


@bot.tree.command(name="ลบสต็อก", description="[ 🗑️ ลบหรือล้างสต็อกสินค้า ]")
@app_commands.autocomplete(รหัสสินค้า=product_autocomplete)
@app_commands.describe(รหัสสินค้า="เลือกสินค้าที่ต้องการลบสต็อก", โอกาส_เปอร์เซ็นต์="ระบุเรท % ที่จะลบ (เว้นว่างเพื่อล้างทั้งหมด)")
async def delete_stock_cmd(interaction: discord.Interaction, รหัสสินค้า: str, โอกาส_เปอร์เซ็นต์: Optional[str] = None):
    if not await is_owner_interaction(interaction):
        return
    stock = await get_product_stock(รหัสสินค้า)
    chances = stock.setdefault("chances", {})
    if โอกาส_เปอร์เซ็นต์ and โอกาส_เปอร์เซ็นต์.strip():
        chances.pop(โอกาส_เปอร์เซ็นต์.strip(), None)
    else:
        stock["chances"] = {}
    await save_product_stock(รหัสสินค้า, stock)

    await interaction.response.send_message(
        embed=discord.Embed(
            title="``✅`` ลบ/ล้างสต็อกสินค้าสำเร็จ",
            description=f"รหัสสินค้า: `{รหัสสินค้า}`",
            color=0x00FF00,
        ),
        ephemeral=True,
    )


@bot.tree.command(name="จัดการยอดเงิน", description="[ 💳 เพิ่มหรือลดพอยต์ของผู้ใช้ทันที ]")
@app_commands.describe(ผู้ใช้="เลือกผู้ใช้ในเซิร์ฟเวอร์", ประเภท="เลือกเพิ่มเงินหรือลดเงิน", จำนวนเงิน="จำนวนเงิน (บาท)")
@app_commands.choices(
    ประเภท=[
        app_commands.Choice(name="เพิ่มเงิน (add)", value="add"),
        app_commands.Choice(name="ลดเงิน (remove)", value="remove"),
    ]
)
async def manage_balance_cmd(
    interaction: discord.Interaction,
    ผู้ใช้: discord.User,
    ประเภท: app_commands.Choice[str],
    จำนวนเงิน: float,
):
    if not await is_owner_interaction(interaction):
        return
    action = ประเภท.value
    user_data = await topup_system.load_user_data(ผู้ใช้.id)
    signed_amount = จำนวนเงิน

    if action == "add":
        user_data["point"] = float(user_data.get("point", 0)) + จำนวนเงิน
        user_data["pointall"] = float(user_data.get("pointall", 0)) + จำนวนเงิน
    elif action == "remove":
        user_data["point"] = max(0.0, float(user_data.get("point", 0)) - จำนวนเงิน)
        signed_amount = -จำนวนเงิน

    await topup_system.save_user_data(ผู้ใช้.id, user_data)

    try:
        log_ch_id = int(bot_config.get("topupChannelId") or LOG_TOPUP_CHANNEL_ID)
        log_channel = bot.get_channel(log_ch_id) or await bot.fetch_channel(log_ch_id)
        if log_channel:
            await Logger.send_balance_log(interaction.user, ผู้ใช้, signed_amount, user_data["point"], action, log_channel)
    except Exception:
        pass

    await interaction.response.send_message(
        embed=discord.Embed(
            title="``✅`` จัดการยอดเงินสำเร็จ",
            description=(
                f"👤 ผู้ใช้: {ผู้ใช้.mention} (`{ผู้ใช้.id}`)\n"
                f"⚙️ การกระทำ: `{'เพิ่มเงิน' if action == 'add' else 'ลดเงิน'}`\n"
                f"💰 จำนวน: `{จำนวนเงิน} บาท`\n"
                f"💳 ยอดใหม่: `{user_data['point']:.2f} บาท`"
            ),
            color=0x00FF00,
        ),
        ephemeral=True,
    )


@bot.tree.command(name="ตั้งค่าเติมเงิน", description="[ ⚙️ ตั้งค่าเบอร์วอเลท เลขบัญชี ชื่อบัญชี และ QR Code ]")
@app_commands.describe(
    เบอร์วอเลท="เบอร์ TrueMoney รับซองอั่งเปา",
    เลขบัญชี="เลขบัญชีธนาคารหรือพร้อมเพย์",
    ชื่อบัญชี="ชื่อบัญชีรับเงิน",
    ลิงก์_qr="ลิงก์รูปภาพ QR Code (URL)",
)
async def config_topup_cmd(
    interaction: discord.Interaction,
    เบอร์วอเลท: Optional[str] = None,
    เลขบัญชี: Optional[str] = None,
    ชื่อบัญชี: Optional[str] = None,
    ลิงก์_qr: Optional[str] = None,
):
    if not await is_owner_interaction(interaction):
        return
    if เบอร์วอเลท:
        bot_config["truemoneyPhone"] = เบอร์วอเลท
    if เลขบัญชี:
        bot_config["bankPromptPay"] = เลขบัญชี
    if ชื่อบัญชี:
        bot_config["bankAccountName"] = ชื่อบัญชี
    if ลิงก์_qr:
        bot_config["bankQrUrl"] = ลิงก์_qr

    await save_json(CONFIG_FILE_PATH, bot_config)
    topup_system.phone_number = bot_config["truemoneyPhone"]

    embed = discord.Embed(
        title="``✅`` บันทึกการตั้งค่าการเติมเงินสำเร็จ",
        description=(
            f"🧧 เบอร์ทรูมันนี่: `{bot_config['truemoneyPhone']}`\n"
            f"💳 พร้อมเพย์/เลขบัญชี: `{bot_config['bankPromptPay']}`\n"
            f"👤 ชื่อบัญชี: `{bot_config['bankAccountName']}`\n"
            f"🖼️ รูป QR Code: [คลิกดูรูป]({bot_config['bankQrUrl']})"
        ),
        color=0x00FF00,
    )
    embed.set_image(url=bot_config["bankQrUrl"])
    await interaction.response.send_message(embed=embed, ephemeral=True)


if __name__ == "__main__":

 server_on()

bot.run(os.getenv('TOKEN'))