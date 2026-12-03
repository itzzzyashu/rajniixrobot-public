import os
import shutil

from telethon.tl.types import DocumentAttributeSticker, InputStickerSetEmpty

from PIL import Image, ImageOps


async def black_border(client, message):
    try:
        reply = await message.get_reply_message()
        userid = str(message.chat_id)
        if not os.path.isdir(f"./DOWNLOADS/{userid}"):
            os.makedirs(f"./DOWNLOADS/{userid}")
        download_location = "./DOWNLOADS" + "/" + userid + "/" + userid + ".jpg"
        edit_img_loc = "./DOWNLOADS" + "/" + userid + "/" + "imaged-black-border.png"
        if reply is not None:
            msg = await _send_reply_text(client, message, reply, 
                "Downloading image")
            a = await client.download_media(reply,
                                            file=download_location)
            await msg.edit("Processing Image...")
            img = Image.open(a)
            img_with_border = ImageOps.expand(img, border=100, fill="black")
            img_with_border.save(edit_img_loc)
            await _send_file(client, message, edit_img_loc, reply_to=reply, kind="photo")
            await msg.delete()
        else:
            await _send_text(client, message, "Why did you delete that??")
        try:
            shutil.rmtree(f"./DOWNLOADS/{userid}")
        except Exception:
            pass
    except Exception as e:
        print("black_border-error - " + str(e))
        if "USER_IS_BLOCKED" in str(e):
            return
        try:
            await _send_reply_text(client, message, reply, "Something went wrong!")
        except Exception:
            return


async def green_border(client, message):
    try:
        reply = await message.get_reply_message()
        userid = str(message.chat_id)
        if not os.path.isdir(f"./DOWNLOADS/{userid}"):
            os.makedirs(f"./DOWNLOADS/{userid}")
        download_location = "./DOWNLOADS" + "/" + userid + "/" + userid + ".jpg"
        edit_img_loc = "./DOWNLOADS" + "/" + userid + "/" + "imaged-green-border.png"
        if reply is not None:
            msg = await _send_reply_text(client, message, reply, 
                "Downloading image")
            a = await client.download_media(reply,
                                            file=download_location)
            await msg.edit("Processing Image...")
            img = Image.open(a)
            img_with_border = ImageOps.expand(img, border=100, fill="green")
            img_with_border.save(edit_img_loc)
            await _send_file(client, message, edit_img_loc, reply_to=reply, kind="photo")
            await msg.delete()
        else:
            await _send_text(client, message, "Why did you delete that??")
        try:
            shutil.rmtree(f"./DOWNLOADS/{userid}")
        except Exception:
            pass
    except Exception as e:
        print("green_border-error - " + str(e))
        if "USER_IS_BLOCKED" in str(e):
            return
        try:
            await _send_reply_text(client, message, reply, "Something went wrong!")
        except Exception:
            return


async def blue_border(client, message):
    try:
        reply = await message.get_reply_message()
        userid = str(message.chat_id)
        if not os.path.isdir(f"./DOWNLOADS/{userid}"):
            os.makedirs(f"./DOWNLOADS/{userid}")
        download_location = "./DOWNLOADS" + "/" + userid + "/" + userid + ".jpg"
        edit_img_loc = "./DOWNLOADS" + "/" + userid + "/" + "imaged-blue-border.png"
        if reply is not None:
            msg = await _send_reply_text(client, message, reply, 
                "Downloading image")
            a = await client.download_media(reply,
                                            file=download_location)
            await msg.edit("Processing Image...")
            img = Image.open(a)
            img_with_border = ImageOps.expand(img, border=100, fill="blue")
            img_with_border.save(edit_img_loc)
            await _send_file(client, message, edit_img_loc, reply_to=reply, kind="photo")
            await msg.delete()
        else:
            await _send_text(client, message, "Why did you delete that??")
        try:
            shutil.rmtree(f"./DOWNLOADS/{userid}")
        except Exception:
            pass
    except Exception as e:
        print("blue_border-error - " + str(e))
        if "USER_IS_BLOCKED" in str(e):
            return
        try:
            await _send_reply_text(client, message, reply, "Something went wrong!")
        except Exception:
            return


async def red_border(client, message):
    try:
        reply = await message.get_reply_message()
        userid = str(message.chat_id)
        if not os.path.isdir(f"./DOWNLOADS/{userid}"):
            os.makedirs(f"./DOWNLOADS/{userid}")
        download_location = "./DOWNLOADS" + "/" + userid + "/" + userid + ".jpg"
        edit_img_loc = "./DOWNLOADS" + "/" + userid + "/" + "imaged-red-border.png"
        if reply is not None:
            msg = await _send_reply_text(client, message, reply, 
                "Downloading image")
            a = await client.download_media(reply,
                                            file=download_location)
            await msg.edit("Processing Image...")
            img = Image.open(a)
            img_with_border = ImageOps.expand(img, border=100, fill="red")
            img_with_border.save(edit_img_loc)
            await _send_file(client, message, edit_img_loc, reply_to=reply, kind="photo")
            await msg.delete()
        else:
            await _send_text(client, message, "Why did you delete that??")
        try:
            shutil.rmtree(f"./DOWNLOADS/{userid}")
        except Exception:
            pass
    except Exception as e:
        print("red_border-error - " + str(e))
        if "USER_IS_BLOCKED" in str(e):
            return
        try:
            await _send_reply_text(client, message, reply, "Something went wrong!")
        except Exception:
            return


# Telethon helper functions
async def _send_text(client, message, text, reply_to=None, **kwargs):
    target_id = reply_to.id if reply_to is not None else message.id
    kwargs.pop("link_preview_options", None)
    return await client.send_message(message.chat_id, text, reply_to=target_id, **kwargs)

async def _send_reply_text(client, message, reply, text, **kwargs):
    return await _send_text(client, message, text, reply_to=reply, **kwargs)

async def _send_file(client, message, file, reply_to=None, kind="photo", **kwargs):
    target_id = reply_to.id if reply_to is not None else message.id
    if kind == "document":
        kwargs["force_document"] = True
    elif kind == "sticker":
        kwargs["force_document"] = False
        kwargs["attributes"] = [DocumentAttributeSticker(alt="🙂", stickerset=InputStickerSetEmpty())]
    async with client.action(message.chat_id, "document" if kind == "document" else "photo"):
        return await client.send_file(message.chat_id, file, reply_to=target_id, **kwargs)
