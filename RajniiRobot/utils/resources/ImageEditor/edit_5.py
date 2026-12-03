import asyncio
import os
import shutil

from telethon.tl.types import DocumentAttributeSticker, InputStickerSetEmpty


async def normalglitch_1(client, message):
    try:
        reply = await message.get_reply_message()
        userid = str(message.chat_id)
        if not os.path.isdir(f"./DOWNLOADS/{userid}"):
            os.makedirs(f"./DOWNLOADS/{userid}")
        download_location = "./DOWNLOADS" + "/" + userid + "/" + userid + ".jpg"
        edit_img_loc = "./DOWNLOADS" + "/" + userid + "/" + "normalglitch_1.jpg"
        if reply is not None:
            msg = await _send_reply_text(client, message, reply, 
                "Downloading image")
            await client.download_media(reply,
                                        file=download_location)
            await msg.edit("Processing Image...")
            cd = [
                "glitch_this", "-c", "-o", edit_img_loc, download_location, "1"
            ]
            process = await asyncio.create_subprocess_exec(
                *cd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE)
            await process.communicate()
            await _send_file(client, message, edit_img_loc, reply_to=reply, kind="photo")
            await msg.delete()
        else:
            await _send_text(client, message, "Why did you delete that??")
        try:
            shutil.rmtree(f"./DOWNLOADS/{userid}")
        except Exception:
            pass
    except Exception as e:
        print("normalglitch_1-error - " + str(e))
        if "USER_IS_BLOCKED" in str(e):
            return
        try:
            await _send_reply_text(client, message, reply, "Something went wrong!")
        except Exception:
            return


async def normalglitch_2(client, message):
    try:
        reply = await message.get_reply_message()
        userid = str(message.chat_id)
        if not os.path.isdir(f"./DOWNLOADS/{userid}"):
            os.makedirs(f"./DOWNLOADS/{userid}")
        download_location = "./DOWNLOADS" + "/" + userid + "/" + userid + ".jpg"
        edit_img_loc = "./DOWNLOADS" + "/" + userid + "/" + "normalglitch_2.jpg"
        if reply is not None:
            msg = await _send_reply_text(client, message, reply, 
                "Downloading image")
            await client.download_media(reply,
                                        file=download_location)
            await msg.edit("Processing Image...")
            cd = [
                "glitch_this", "-c", "-o", edit_img_loc, download_location, "2"
            ]
            process = await asyncio.create_subprocess_exec(
                *cd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE)
            await process.communicate()
            await _send_file(client, message, edit_img_loc, reply_to=reply, kind="photo")
            await msg.delete()
        else:
            await _send_text(client, message, "Why did you delete that??")
        try:
            shutil.rmtree(f"./DOWNLOADS/{userid}")
        except Exception:
            pass
    except Exception as e:
        print("normalglitch_2-error - " + str(e))
        if "USER_IS_BLOCKED" in str(e):
            return
        try:
            await _send_reply_text(client, message, reply, "Something went wrong!")
        except Exception:
            return


async def normalglitch_3(client, message):
    try:
        reply = await message.get_reply_message()
        userid = str(message.chat_id)
        if not os.path.isdir(f"./DOWNLOADS/{userid}"):
            os.makedirs(f"./DOWNLOADS/{userid}")
        download_location = "./DOWNLOADS" + "/" + userid + "/" + userid + ".jpg"
        edit_img_loc = "./DOWNLOADS" + "/" + userid + "/" + "normalglitch_3.jpg"
        if reply is not None:
            msg = await _send_reply_text(client, message, reply, 
                "Downloading image")
            await client.download_media(reply,
                                        file=download_location)
            await msg.edit("Processing Image...")
            cd = [
                "glitch_this", "-c", "-o", edit_img_loc, download_location, "3"
            ]
            process = await asyncio.create_subprocess_exec(
                *cd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE)
            await process.communicate()
            await _send_file(client, message, edit_img_loc, reply_to=reply, kind="photo")
            await msg.delete()
        else:
            await _send_text(client, message, "Why did you delete that??")
        try:
            shutil.rmtree(f"./DOWNLOADS/{userid}")
        except Exception:
            pass
    except Exception as e:
        print("normalglitch_3-error - " + str(e))
        if "USER_IS_BLOCKED" in str(e):
            return
        try:
            await _send_reply_text(client, message, reply, "Something went wrong!")
        except Exception:
            return


async def normalglitch_4(client, message):
    try:
        reply = await message.get_reply_message()
        userid = str(message.chat_id)
        if not os.path.isdir(f"./DOWNLOADS/{userid}"):
            os.makedirs(f"./DOWNLOADS/{userid}")
        download_location = "./DOWNLOADS" + "/" + userid + "/" + userid + ".jpg"
        edit_img_loc = "./DOWNLOADS" + "/" + userid + "/" + "normalglitch_4.jpg"
        if reply is not None:
            msg = await _send_reply_text(client, message, reply, 
                "Downloading image")
            await client.download_media(reply,
                                        file=download_location)
            await msg.edit("Processing Image...")
            cd = [
                "glitch_this", "-c", "-o", edit_img_loc, download_location, "4"
            ]
            process = await asyncio.create_subprocess_exec(
                *cd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE)
            await process.communicate()
            await _send_file(client, message, edit_img_loc, reply_to=reply, kind="photo")
            await msg.delete()
        else:
            await _send_text(client, message, "Why did you delete that??")
        try:
            shutil.rmtree(f"./DOWNLOADS/{userid}")
        except Exception:
            pass
    except Exception as e:
        print("normalglitch_4-error - " + str(e))
        if "USER_IS_BLOCKED" in str(e):
            return
        try:
            await _send_reply_text(client, message, reply, "Something went wrong!")
        except Exception:
            return


async def normalglitch_5(client, message):
    try:
        reply = await message.get_reply_message()
        userid = str(message.chat_id)
        if not os.path.isdir(f"./DOWNLOADS/{userid}"):
            os.makedirs(f"./DOWNLOADS/{userid}")
        download_location = "./DOWNLOADS" + "/" + userid + "/" + userid + ".jpg"
        edit_img_loc = "./DOWNLOADS" + "/" + userid + "/" + "normalglitch_5.jpg"
        if reply is not None:
            msg = await _send_reply_text(client, message, reply, 
                "Downloading image")
            await client.download_media(reply,
                                        file=download_location)
            await msg.edit("Processing Image...")
            cd = [
                "glitch_this", "-c", "-o", edit_img_loc, download_location, "5"
            ]
            process = await asyncio.create_subprocess_exec(
                *cd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE)
            await process.communicate()
            await _send_file(client, message, edit_img_loc, reply_to=reply, kind="photo")
            await msg.delete()
        else:
            await _send_text(client, message, "Why did you delete that??")
        try:
            shutil.rmtree(f"./DOWNLOADS/{userid}")
        except Exception:
            pass
    except Exception as e:
        print("normalglitch_5-error - " + str(e))
        if "USER_IS_BLOCKED" in str(e):
            return
        try:
            await _send_reply_text(client, message, reply, "Something went wrong!")
        except Exception:
            return


async def scanlineglitch_1(client, message):
    try:
        reply = await message.get_reply_message()
        userid = str(message.chat_id)
        if not os.path.isdir(f"./DOWNLOADS/{userid}"):
            os.makedirs(f"./DOWNLOADS/{userid}")
        download_location = "./DOWNLOADS" + "/" + userid + "/" + userid + ".jpg"
        edit_img_loc = "./DOWNLOADS" + "/" + userid + "/" + "scanlineglitch_1.jpg"
        if reply is not None:
            msg = await _send_reply_text(client, message, reply, 
                "Downloading image")
            await client.download_media(reply,
                                        file=download_location)
            await msg.edit("Processing Image...")
            cd = [
                "glitch_this", "-c", "-s", "-o", edit_img_loc,
                download_location, "1"
            ]
            process = await asyncio.create_subprocess_exec(
                *cd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE)
            await process.communicate()
            await _send_file(client, message, edit_img_loc, reply_to=reply, kind="photo")
            await msg.delete()
        else:
            await _send_text(client, message, "Why did you delete that??")
        try:
            shutil.rmtree(f"./DOWNLOADS/{userid}")
        except Exception:
            pass
    except Exception as e:
        print("scanlineglitch_1-error - " + str(e))
        if "USER_IS_BLOCKED" in str(e):
            return
        try:
            await _send_reply_text(client, message, reply, "Something went wrong!")
        except Exception:
            return


async def scanlineglitch_2(client, message):
    try:
        reply = await message.get_reply_message()
        userid = str(message.chat_id)
        if not os.path.isdir(f"./DOWNLOADS/{userid}"):
            os.makedirs(f"./DOWNLOADS/{userid}")
        download_location = "./DOWNLOADS" + "/" + userid + "/" + userid + ".jpg"
        edit_img_loc = "./DOWNLOADS" + "/" + userid + "/" + "scanlineglitch_2.jpg"
        if reply is not None:
            msg = await _send_reply_text(client, message, reply, 
                "Downloading image")
            await client.download_media(reply,
                                        file=download_location)
            await msg.edit("Processing Image...")
            cd = [
                "glitch_this", "-c", "-s", "-o", edit_img_loc,
                download_location, "2"
            ]
            process = await asyncio.create_subprocess_exec(
                *cd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE)
            await process.communicate()
            await _send_file(client, message, edit_img_loc, reply_to=reply, kind="photo")
            await msg.delete()
        else:
            await _send_text(client, message, "Why did you delete that??")
        try:
            shutil.rmtree(f"./DOWNLOADS/{userid}")
        except Exception:
            pass
    except Exception as e:
        print("scanlineglitch_2-error - " + str(e))
        if "USER_IS_BLOCKED" in str(e):
            return
        try:
            await _send_reply_text(client, message, reply, "Something went wrong!")
        except Exception:
            return


async def scanlineglitch_3(client, message):
    try:
        reply = await message.get_reply_message()
        userid = str(message.chat_id)
        if not os.path.isdir(f"./DOWNLOADS/{userid}"):
            os.makedirs(f"./DOWNLOADS/{userid}")
        download_location = "./DOWNLOADS" + "/" + userid + "/" + userid + ".jpg"
        edit_img_loc = "./DOWNLOADS" + "/" + userid + "/" + "scanlineglitch_3.jpg"
        if reply is not None:
            msg = await _send_reply_text(client, message, reply, 
                "Downloading image")
            await client.download_media(reply,
                                        file=download_location)
            await msg.edit("Processing Image...")
            cd = [
                "glitch_this", "-c", "-s", "-o", edit_img_loc,
                download_location, "3"
            ]
            process = await asyncio.create_subprocess_exec(
                *cd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE)
            await process.communicate()
            await _send_file(client, message, edit_img_loc, reply_to=reply, kind="photo")
            await msg.delete()
        else:
            await _send_text(client, message, "Why did you delete that??")
        try:
            shutil.rmtree(f"./DOWNLOADS/{userid}")
        except Exception:
            pass
    except Exception as e:
        print("scanlineglitch_3-error - " + str(e))
        if "USER_IS_BLOCKED" in str(e):
            return
        try:
            await _send_reply_text(client, message, reply, "Something went wrong!")
        except Exception:
            return


async def scanlineglitch_4(client, message):
    try:
        reply = await message.get_reply_message()
        userid = str(message.chat_id)
        if not os.path.isdir(f"./DOWNLOADS/{userid}"):
            os.makedirs(f"./DOWNLOADS/{userid}")
        download_location = "./DOWNLOADS" + "/" + userid + "/" + userid + ".jpg"
        edit_img_loc = "./DOWNLOADS" + "/" + userid + "/" + "scanlineglitch_4.jpg"
        if reply is not None:
            msg = await _send_reply_text(client, message, reply, 
                "Downloading image")
            await client.download_media(reply,
                                        file=download_location)
            await msg.edit("Processing Image...")
            cd = [
                "glitch_this", "-c", "-s", "-o", edit_img_loc,
                download_location, "4"
            ]
            process = await asyncio.create_subprocess_exec(
                *cd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE)
            await process.communicate()
            await _send_file(client, message, edit_img_loc, reply_to=reply, kind="photo")
            await msg.delete()
        else:
            await _send_text(client, message, "Why did you delete that??")
        try:
            shutil.rmtree(f"./DOWNLOADS/{userid}")
        except Exception:
            pass
    except Exception as e:
        print("scanlineglitch_4-error - " + str(e))
        if "USER_IS_BLOCKED" in str(e):
            return
        try:
            await _send_reply_text(client, message, reply, "Something went wrong!")
        except Exception:
            return


async def scanlineglitch_5(client, message):
    try:
        reply = await message.get_reply_message()
        userid = str(message.chat_id)
        if not os.path.isdir(f"./DOWNLOADS/{userid}"):
            os.makedirs(f"./DOWNLOADS/{userid}")
        download_location = "./DOWNLOADS" + "/" + userid + "/" + userid + ".jpg"
        edit_img_loc = "./DOWNLOADS" + "/" + userid + "/" + "scanlineglitch_5.jpg"
        if reply is not None:
            msg = await _send_reply_text(client, message, reply, 
                "Downloading image")
            await client.download_media(reply,
                                        file=download_location)
            await msg.edit("Processing Image...")
            cd = [
                "glitch_this", "-c", "-s", "-o", edit_img_loc,
                download_location, "5"
            ]
            process = await asyncio.create_subprocess_exec(
                *cd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE)
            await process.communicate()
            await _send_file(client, message, edit_img_loc, reply_to=reply, kind="photo")
            await msg.delete()
        else:
            await _send_text(client, message, "Why did you delete that??")
        try:
            shutil.rmtree(f"./DOWNLOADS/{userid}")
        except Exception:
            pass
    except Exception as e:
        print("scanlineglitch_5-error - " + str(e))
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
