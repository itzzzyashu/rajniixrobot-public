import os
import shutil

from telethon.tl.types import DocumentAttributeSticker, InputStickerSetEmpty

import cv2
from PIL import Image, ImageEnhance, ImageFilter


async def bright(client, message):
    try:
        reply = await message.get_reply_message()
        userid = str(message.chat_id)
        if not os.path.isdir(f"./DOWNLOADS/{userid}"):
            os.makedirs(f"./DOWNLOADS/{userid}")
        download_location = "./DOWNLOADS" + "/" + userid + "/" + userid + ".jpg"
        edit_img_loc = "./DOWNLOADS" + "/" + userid + "/" + "brightness.jpg"
        if reply is not None:
            msg = await _send_reply_text(client, message, reply, 
                "Downloading image")
            a = await client.download_media(reply,
                                            file=download_location)
            await msg.edit("Processing Image...")
            image = Image.open(a)
            brightness = ImageEnhance.Brightness(image)
            brightness.enhance(1.5).save(edit_img_loc)
            await _send_file(client, message, edit_img_loc, reply_to=reply, kind="photo")
            await msg.delete()
        else:
            await _send_text(client, message, "Why did you delete that??")
        try:
            shutil.rmtree(f"./DOWNLOADS/{userid}")
        except Exception:
            pass
    except Exception as e:
        print("bright-error - " + str(e))
        if "USER_IS_BLOCKED" in str(e):
            return
        try:
            await _send_reply_text(client, message, reply, "Something went wrong!")
        except Exception:
            return


async def mix(client, message):
    try:
        reply = await message.get_reply_message()
        userid = str(message.chat_id)
        if not os.path.isdir(f"./DOWNLOADS/{userid}"):
            os.makedirs(f"./DOWNLOADS/{userid}")
        download_location = "./DOWNLOADS" + "/" + userid + "/" + userid + ".jpg"
        edit_img_loc = "./DOWNLOADS" + "/" + userid + "/" + "mix.jpg"
        if reply is not None:
            msg = await _send_reply_text(client, message, reply, 
                "Downloading image")
            a = await client.download_media(reply,
                                            file=download_location)
            await msg.edit("Processing Image...")
            image = Image.open(a)
            red, green, blue = image.split()
            new_image = Image.merge("RGB", (green, red, blue))
            new_image.save(edit_img_loc)
            await _send_file(client, message, edit_img_loc, reply_to=reply, kind="photo")
            await msg.delete()
        else:
            await _send_text(client, message, "Why did you delete that??")
        try:
            shutil.rmtree(f"./DOWNLOADS/{userid}")
        except Exception:
            pass
    except Exception as e:
        print("mix-error - " + str(e))
        if "USER_IS_BLOCKED" in str(e):
            return
        try:
            await _send_reply_text(client, message, reply, "Something went wrong!")
        except Exception:
            return


async def black_white(client, message):
    try:
        reply = await message.get_reply_message()
        userid = str(message.chat_id)
        if not os.path.isdir(f"./DOWNLOADS/{userid}"):
            os.makedirs(f"./DOWNLOADS/{userid}")
        download_location = "./DOWNLOADS" + "/" + userid + "/" + userid + ".jpg"
        edit_img_loc = "./DOWNLOADS" + "/" + userid + "/" + "black_white.jpg"
        if reply is not None:
            msg = await _send_reply_text(client, message, reply, 
                "Downloading image")
            a = await client.download_media(reply,
                                            file=download_location)
            await msg.edit("Processing Image...")
            image_file = cv2.imread(a)
            grayImage = cv2.cvtColor(image_file, cv2.COLOR_BGR2GRAY)
            cv2.imwrite(edit_img_loc, grayImage)
            await _send_file(client, message, edit_img_loc, reply_to=reply, kind="photo")
            await msg.delete()
        else:
            await _send_text(client, message, "Why did you delete that??")
        try:
            shutil.rmtree(f"./DOWNLOADS/{userid}")
        except Exception:
            pass
    except Exception as e:
        print("black_white-error - " + str(e))
        if "USER_IS_BLOCKED" in str(e):
            return
        try:
            await _send_reply_text(client, message, reply, "Something went wrong!")
        except Exception:
            return


async def normal_blur(client, message):
    try:
        reply = await message.get_reply_message()
        userid = str(message.chat_id)
        if not os.path.isdir(f"./DOWNLOADS/{userid}"):
            os.makedirs(f"./DOWNLOADS/{userid}")
        download_location = "./DOWNLOADS" + "/" + userid + "/" + userid + ".jpg"
        edit_img_loc = "./DOWNLOADS" + "/" + userid + "/" + "BlurImage.jpg"
        if reply is not None:
            msg = await _send_reply_text(client, message, reply, 
                "Downloading image")
            a = await client.download_media(reply,
                                            file=download_location)
            await msg.edit("Processing Image...")
            OriImage = Image.open(a)
            blurImage = OriImage.filter(ImageFilter.BLUR)
            blurImage.save(edit_img_loc)
            await _send_file(client, message, edit_img_loc, reply_to=reply, kind="photo")
            await msg.delete()
        else:
            await _send_text(client, message, "Why did you delete that??")
        try:
            shutil.rmtree(f"./DOWNLOADS/{userid}")
        except Exception:
            pass
    except Exception as e:
        print("normal_blur-error - " + str(e))
        if "USER_IS_BLOCKED" in str(e):
            return
        try:
            await _send_reply_text(client, message, reply, "Something went wrong!")
        except Exception:
            return


async def g_blur(client, message):
    try:
        reply = await message.get_reply_message()
        userid = str(message.chat_id)
        if not os.path.isdir(f"./DOWNLOADS/{userid}"):
            os.makedirs(f"./DOWNLOADS/{userid}")
        download_location = "./DOWNLOADS" + "/" + userid + "/" + userid + ".jpg"
        edit_img_loc = "./DOWNLOADS" + "/" + userid + "/" + "gaussian_blur.jpg"
        if reply is not None:
            msg = await _send_reply_text(client, message, reply, 
                "Downloading image")
            a = await client.download_media(reply,
                                            file=download_location)
            await msg.edit("Processing Image...")
            im1 = Image.open(a)
            im2 = im1.filter(ImageFilter.GaussianBlur(radius=5))
            im2.save(edit_img_loc)
            await _send_file(client, message, edit_img_loc, reply_to=reply, kind="photo")
            await msg.delete()
        else:
            await _send_text(client, message, "Why did you delete that??")
        try:
            shutil.rmtree(f"./DOWNLOADS/{userid}")
        except Exception:
            pass
    except Exception as e:
        print("g_blur-error - " + str(e))
        if "USER_IS_BLOCKED" in str(e):
            return
        try:
            await _send_reply_text(client, message, reply, "Something went wrong!")
        except Exception:
            return


async def box_blur(client, message):
    try:
        reply = await message.get_reply_message()
        userid = str(message.chat_id)
        if not os.path.isdir(f"./DOWNLOADS/{userid}"):
            os.makedirs(f"./DOWNLOADS/{userid}")
        download_location = "./DOWNLOADS" + "/" + userid + "/" + userid + ".jpg"
        edit_img_loc = "./DOWNLOADS" + "/" + userid + "/" + "box_blur.jpg"
        if reply is not None:
            msg = await _send_reply_text(client, message, reply, 
                "Downloading image")
            a = await client.download_media(reply,
                                            file=download_location)
            await msg.edit("Processing Image...")
            im1 = Image.open(a)
            im2 = im1.filter(ImageFilter.BoxBlur(0))
            im2.save(edit_img_loc)
            await _send_file(client, message, edit_img_loc, reply_to=reply, kind="photo")
            await msg.delete()
        else:
            await _send_text(client, message, "Why did you delete that??")
        try:
            shutil.rmtree(f"./DOWNLOADS/{userid}")
        except Exception:
            pass
    except Exception as e:
        print("box_blur-error - " + str(e))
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
