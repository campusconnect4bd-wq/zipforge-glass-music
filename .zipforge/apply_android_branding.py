import argparse
import base64
import os
import re
import shutil
import struct
import subprocess
import xml.etree.ElementTree as ET

ANDROID_NS = "http://schemas.android.com/apk/res/android"
ET.register_namespace("android", ANDROID_NS)
ET.register_namespace("tools", "http://schemas.android.com/tools")
ET.register_namespace("app", "http://schemas.android.com/apk/res-auto")

IMAGE_EXTS = (".png", ".jpg", ".jpeg", ".webp")
SKIP_DIRS = {".git", ".zipforge", ".gradle", "node_modules", ".idea", ".dart_tool", ".kotlin"}

def find_im_cmd():
    if shutil.which("magick"):
        return ["magick"]
    if shutil.which("convert"):
        return ["convert"]
    return None

def get_image_size(path):
    try:
        with open(path, "rb") as f:
            head = f.read(24)
        if len(head) >= 24 and head[:8] == b"\x89PNG\r\n\x1a\n":
            w, h = struct.unpack(">II", head[16:24])
            if w > 0 and h > 0:
                return w, h
    except Exception:
        pass
    try:
        from PIL import Image
        with Image.open(path) as img:
            return img.size
    except Exception:
        pass
    if shutil.which("identify"):
        try:
            out = subprocess.check_output(["identify", "-format", "%w %h", path], stderr=subprocess.DEVNULL).decode().strip().split()
            if len(out) == 2:
                return int(out[0]), int(out[1])
        except Exception:
            pass
    return None

def size_from_filename(name, default_w=256, default_h=256):
    m = re.search(r"(\d{2,4})x(\d{2,4})", name)
    if m:
        return max(16, int(m.group(1))), max(16, int(m.group(2)))
    m2 = re.search(r"[-_](\d{2,4})\.", name)
    if m2:
        sz = max(16, int(m2.group(1)))
        return sz, sz
    return default_w, default_h

def resize_image(src_path, dst_path, width, height=None):
    height = height or width
    ext = os.path.splitext(dst_path)[1].lower()
    try:
        from PIL import Image
        with Image.open(src_path) as img:
            img = img.convert("RGBA").resize((width, height), Image.Resampling.LANCZOS)
            if ext in (".jpg", ".jpeg"):
                bg = Image.new("RGB", (width, height), (11, 15, 23))
                bg.paste(img, (0, 0), img)
                bg.save(dst_path, format="JPEG", quality=92)
            elif ext == ".ico":
                img.save(dst_path, format="ICO", sizes=[(min(width, 256), min(height, 256))])
            elif ext == ".webp":
                img.save(dst_path, format="WEBP", quality=92)
            else:
                img.save(dst_path, format="PNG")
        return True
    except Exception:
        pass

    im = find_im_cmd()
    if im:
        try:
            if ext in (".jpg", ".jpeg"):
                cmd = im + [src_path, "-resize", f"{width}x{height}!", "-background", "#0B0F17", "-alpha", "remove", "-alpha", "off", dst_path]
            else:
                cmd = im + [src_path, "-alpha", "on", "-resize", f"{width}x{height}!", dst_path]
            subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return True
        except Exception:
            pass

    if ext == ".png" and os.path.abspath(src_path) != os.path.abspath(dst_path):
        shutil.copyfile(src_path, dst_path)
        return True
    return False

def create_round_mipmap(src_path, dst_path, size):
    im = find_im_cmd()
    if im:
        try:
            c = size / 2.0
            r = c - 0.5
            cmd = im + [
                src_path,
                "-alpha", "set",
                "-resize", f"{size}x{size}!",
                "(",
                "-size", f"{size}x{size}", "xc:none",
                "-fill", "white",
                "-draw", f"circle {c},{c} {c},{c - r}",
                ")",
                "-compose", "DstIn", "-composite",
                dst_path,
            ]
            subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return True
        except Exception:
            pass
    return resize_image(src_path, dst_path, size, size)

def create_splash_image(icon_path, bg_path, dst_path, width, height):
    logo_sz = max(96, min(512, int(min(width, height) * 0.34)))
    im = find_im_cmd()
    ext = os.path.splitext(dst_path)[1].lower()
    if im:
        try:
            bg_src = bg_path if (bg_path and os.path.isfile(bg_path)) else None
            if bg_src:
                cmd = im + [
                    bg_src, "-resize", f"{width}x{height}!",
                    "(", icon_path, "-alpha", "on", "-resize", f"{logo_sz}x{logo_sz}!", ")",
                    "-gravity", "center", "-compose", "Over", "-composite"
                ]
            else:
                cmd = im + [
                    "-size", f"{width}x{height}", "xc:#0B0F17",
                    "(", icon_path, "-alpha", "on", "-resize", f"{logo_sz}x{logo_sz}!", ")",
                    "-gravity", "center", "-compose", "Over", "-composite"
                ]
            if ext in (".jpg", ".jpeg"):
                cmd += ["-background", "#0B0F17", "-alpha", "remove", "-alpha", "off"]
            cmd.append(dst_path)
            subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return True
        except Exception:
            pass
    return resize_image(icon_path, dst_path, width, height)

def register_xml_namespaces(path):
    try:
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            head = f.read(4096)
        for prefix, uri in re.findall(r'xmlns:([A-Za-z0-9_.-]+)\s*=\s*["\']([^"\']+)["\']', head):
            ET.register_namespace(prefix, uri)
    except Exception:
        pass

def apply_safe_area_fix(main_dir):
    # Capacitor apps only: when MainActivity is a BridgeActivity,
    # Android 15+ draws the WebView edge-to-edge, so the top of the
    # page slides under the status bar (unreadable, hard to tap)
    # and the bottom under the navigation bar. Pad the WebView by
    # the system-bar insets so the page always sits in the safe
    # area, the way a native app lays out. Fail-soft: any mismatch
    # leaves the file untouched.
    java_root = os.path.join(main_dir, "java")
    if not os.path.isdir(java_root):
        return
    for root, _, files in os.walk(java_root):
        if "MainActivity.java" not in files:
            continue
        path = os.path.join(root, "MainActivity.java")
        try:
            with open(path, "r", encoding="utf-8", errors="ignore") as f:
                src = f.read()
        except Exception:
            continue
        if "BridgeActivity" not in src:
            continue
        if "ZipForgeBarStyle" in src:
            continue
        try:
            patched = patch_main_activity_safe_area(src)
        except Exception:
            patched = None
        if patched and patched != src:
            try:
                with open(path, "w", encoding="utf-8") as f:
                    f.write(patched)
                print("ZipForgeSafeArea: safe-area padding added to", path)
            except Exception:
                pass
        else:
            # A Capacitor MainActivity we could not patch means the
            # finished app WILL slide under the status bar on
            # Android 15+ — never let that pass silently.
            print("::warning::ZipForgeSafeArea: could NOT patch", path,
                  "- web content may slide under the status bar")


def patch_main_activity_safe_area(src):
    if "ZipForgeSafeArea" in src and "ZipForgeBarStyle" not in src:
        # An older ZipForge build already patched this file with an
        # earlier safe-area method (the padding-based one, which
        # some WebViews ignore when laying out the page, or the
        # margin-based one without system-bar styling). Strip the
        # old method and the imports it added, then fall through
        # and apply the current version below. Fail loud (None) if
        # the old method cannot be removed cleanly.
        src = re.sub(
            r"    // ZipForgeSafeArea.*?^    \}\n",
            "",
            src,
            flags=re.DOTALL | re.MULTILINE,
        )
        for imp in (
            "import android.os.Bundle;",
            "import androidx.core.graphics.Insets;",
            "import androidx.core.view.ViewCompat;",
            "import androidx.core.view.WindowInsetsCompat;",
        ):
            src = src.replace(imp + "\n", "")
        if "void zipForgeApplySafeArea()" in src:
            return None
    imports = (
        "import android.os.Bundle;\n"
        "import androidx.core.graphics.Insets;\n"
        "import androidx.core.view.ViewCompat;\n"
        "import androidx.core.view.WindowInsetsCompat;\n"
    )
    method = (
        "\n"
        "    // ZipForgeSafeArea: keep web content clear of the status\n"
        "    // bar and navigation bar on edge-to-edge Android versions.\n"
        "    // The system-bar insets are applied as the WebView's\n"
        "    // MARGINS, shrinking the WebView itself: some WebViews\n"
        "    // ignore padding when laying out the page, but margins\n"
        "    // always shrink the viewport the page is laid out in.\n"
        "    // The listener sits on the decor view so it receives the\n"
        "    // insets even if a view in between consumes them first.\n"
        "    // ZipForgeBarStyle: the strips the margins expose show\n"
        "    // the window background, so colour them from the site\n"
        "    // itself (theme-color meta, else the page background)\n"
        "    // and keep the bar icons readable on that colour.\n"
        "    private void zipForgeApplySafeArea() {\n"
        "        try {\n"
        "            final android.webkit.WebView webView = getBridge().getWebView();\n"
        "            if (webView == null) {\n"
        "                return;\n"
        "            }\n"
        "            final android.view.View root = getWindow().getDecorView();\n"
        "            ViewCompat.setOnApplyWindowInsetsListener(\n"
        "                root,\n"
        "                (v, insets) -> {\n"
        "                    Insets bars = insets.getInsets(\n"
        "                        WindowInsetsCompat.Type.systemBars());\n"
        "                    android.view.ViewGroup.LayoutParams lp =\n"
        "                        webView.getLayoutParams();\n"
        "                    if (lp instanceof android.view.ViewGroup.MarginLayoutParams) {\n"
        "                        android.view.ViewGroup.MarginLayoutParams mlp =\n"
        "                            (android.view.ViewGroup.MarginLayoutParams) lp;\n"
        "                        if (mlp.leftMargin != bars.left\n"
        "                                || mlp.topMargin != bars.top\n"
        "                                || mlp.rightMargin != bars.right\n"
        "                                || mlp.bottomMargin != bars.bottom) {\n"
        "                            mlp.setMargins(bars.left, bars.top, bars.right, bars.bottom);\n"
        "                            webView.setLayoutParams(mlp);\n"
        "                        }\n"
        "                    } else {\n"
        "                        webView.setPadding(bars.left, bars.top, bars.right, bars.bottom);\n"
        "                    }\n"
        "                    return insets;\n"
        "                });\n"
        "            final int[] barColorBox = new int[] {\n"
        "                android.graphics.Color.WHITE };\n"
        "            try {\n"
        "                android.graphics.drawable.Drawable wbg =\n"
        "                    webView.getBackground();\n"
        "                if (wbg instanceof android.graphics.drawable.ColorDrawable) {\n"
        "                    int wc = ((android.graphics.drawable.ColorDrawable) wbg)\n"
        "                        .getColor();\n"
        "                    if (android.graphics.Color.alpha(wc) >= 255) {\n"
        "                        barColorBox[0] = wc;\n"
        "                    }\n"
        "                }\n"
        "            } catch (Exception ignored) {\n"
        "            }\n"
        "            final Runnable barApply = new Runnable() {\n"
        "                @Override\n"
        "                public void run() {\n"
        "                    try {\n"
        "                        int c = barColorBox[0];\n"
        "                        getWindow().setBackgroundDrawable(\n"
        "                            new android.graphics.drawable.ColorDrawable(c));\n"
        "                        double lum = (0.299 * android.graphics.Color.red(c)\n"
        "                            + 0.587 * android.graphics.Color.green(c)\n"
        "                            + 0.114 * android.graphics.Color.blue(c)) / 255.0;\n"
        "                        androidx.core.view.WindowInsetsControllerCompat ctl =\n"
        "                            ViewCompat.getWindowInsetsController(root);\n"
        "                        if (ctl != null) {\n"
        "                            ctl.setAppearanceLightStatusBars(lum > 0.5);\n"
        "                            ctl.setAppearanceLightNavigationBars(lum > 0.5);\n"
        "                        }\n"
        "                    } catch (Exception ignored) {\n"
        "                    }\n"
        "                }\n"
        "            };\n"
        "            barApply.run();\n"
        "            final String barJs = \"(function(){function hex(c){if(!c)return '';var a=c.replace('rgb(','').replace('rgba(','').replace(')','').split(',');if(a.length<3)return '';if(a.length>3&&parseFloat(a[3])==0)return '';function h(n){var s=parseInt(n,10).toString(16);return s.length<2?'0'+s:s;}return '#'+h(a[0])+h(a[1])+h(a[2]);}var m=document.querySelector('meta[name=theme-color]');if(m&&m.content){var mx=hex(m.content);if(mx)return mx;return m.content;}var b=document.body?getComputedStyle(document.body).backgroundColor:'';var x=hex(b);if(x)return x;var d=document.documentElement?getComputedStyle(document.documentElement).backgroundColor:'';return hex(d);})()\";\n"
        "            final Runnable barSampler = new Runnable() {\n"
        "                @Override\n"
        "                public void run() {\n"
        "                    try {\n"
        "                        webView.evaluateJavascript(barJs, value -> {\n"
        "                            try {\n"
        "                                if (value == null) {\n"
        "                                    return;\n"
        "                                }\n"
        "                                String hex = value.trim();\n"
        "                                if (hex.length() > 1\n"
        "                                        && hex.charAt(0) == 34) {\n"
        "                                    hex = hex.substring(\n"
        "                                        1, hex.length() - 1);\n"
        "                                }\n"
        "                                if (hex.length() < 4) {\n"
        "                                    return;\n"
        "                                }\n"
        "                                barColorBox[0] =\n"
        "                                    android.graphics.Color.parseColor(hex);\n"
        "                                barApply.run();\n"
        "                            } catch (Exception ignored) {\n"
        "                            }\n"
        "                        });\n"
        "                    } catch (Exception ignored) {\n"
        "                    }\n"
        "                }\n"
        "            };\n"
        "            webView.postDelayed(barSampler, 1200);\n"
        "            webView.postDelayed(barSampler, 3500);\n"
        "            webView.postDelayed(barSampler, 7000);\n"
        "            webView.postDelayed(barSampler, 15000);\n"
        "            ViewCompat.requestApplyInsets(root);\n"
        "        } catch (Exception ignored) {\n"
        "        }\n"
        "    }\n"
    )
    imp_matches = list(re.finditer(r"(?m)^import [^;]+;\s*$", src))
    if imp_matches:
        at = imp_matches[-1].end()
        src = src[:at] + "\n" + imports.rstrip("\n") + src[at:]
    else:
        pkg = re.search(r"(?m)^package [^;]+;\s*$", src)
        if not pkg:
            return None
        at = pkg.end()
        src = src[:at] + "\n" + imports.rstrip("\n") + src[at:]
    cls = re.search(r"class\s+MainActivity\s+extends\s+BridgeActivity\s*\{", src)
    if not cls:
        return None
    at = cls.end()
    src = src[:at] + "\n" + method + src[at:]
    super_call = re.search(r"super\.onCreate\(savedInstanceState\);", src)
    if super_call:
        at = super_call.end()
        src = src[:at] + "\n        zipForgeApplySafeArea();" + src[at:]
    else:
        oncreate = (
            "\n"
            "    @Override\n"
            "    public void onCreate(Bundle savedInstanceState) {\n"
            "        super.onCreate(savedInstanceState);\n"
            "        zipForgeApplySafeArea();\n"
            "    }\n"
        )
        cls2 = re.search(r"class\s+MainActivity\s+extends\s+BridgeActivity\s*\{", src)
        if not cls2:
            return None
        at = cls2.end()
        src = src[:at] + "\n" + oncreate + src[at:]
    if "ZipForgeSafeArea" not in src or "zipForgeApplySafeArea();" not in src:
        return None
    return src


def update_strings_xml(res_dir, app_name):
    values_dir = os.path.join(res_dir, "values")
    os.makedirs(values_dir, exist_ok=True)
    strings_path = os.path.join(values_dir, "strings.xml")
    if os.path.exists(strings_path):
        register_xml_namespaces(strings_path)
        try:
            tree = ET.parse(strings_path)
            root = tree.getroot()
        except Exception:
            root = ET.Element("resources")
            tree = ET.ElementTree(root)
    else:
        root = ET.Element("resources")
        tree = ET.ElementTree(root)

    updated = False
    for elem in root.findall("string"):
        if elem.attrib.get("name") == "app_name":
            elem.text = app_name
            updated = True
        elif elem.attrib.get("name") == "title_activity_main":
            # The launcher shows the ACTIVITY label, and
            # templates (Capacitor) point it at this string,
            # which can hold a stale default name even when
            # app_name is correct -> brand it too.
            elem.text = app_name
    if not updated:
        node = ET.SubElement(root, "string", {"name": "app_name"})
        node.text = app_name
    tree.write(strings_path, encoding="utf-8", xml_declaration=True)

def update_manifest(manifest_path, has_icon):
    if not os.path.exists(manifest_path):
        return
    try:
        register_xml_namespaces(manifest_path)
        tree = ET.parse(manifest_path)
        root = tree.getroot()
        app_el = root.find("application")
        if app_el is not None:
            app_el.attrib[f"{{{ANDROID_NS}}}label"] = "@string/app_name"
            if has_icon:
                app_el.attrib[f"{{{ANDROID_NS}}}icon"] = "@mipmap/ic_launcher"
                app_el.attrib[f"{{{ANDROID_NS}}}roundIcon"] = "@mipmap/ic_launcher_round"
        # Launcher icons show the ACTIVITY label when one
        # is set (Capacitor's template points MainActivity
        # at title_activity_main, which can hold a stale
        # default name) -> repoint every existing activity
        # label at @string/app_name so the home screen
        # shows the branded name too.
        for act in root.iter("activity"):
            if act.attrib.get(f"{{{ANDROID_NS}}}label"):
                act.attrib[f"{{{ANDROID_NS}}}label"] = "@string/app_name"
        for alias in root.iter("activity-alias"):
            if alias.attrib.get(f"{{{ANDROID_NS}}}label"):
                alias.attrib[f"{{{ANDROID_NS}}}label"] = "@string/app_name"
        for provider in root.findall(".//provider"):
            auth = provider.attrib.get(f"{{{ANDROID_NS}}}authorities", "")
            if auth and "com.example." in auth and "${applicationId}" not in auth:
                provider.attrib[f"{{{ANDROID_NS}}}authorities"] = "${applicationId}.fileprovider"
        tree.write(manifest_path, encoding="utf-8", xml_declaration=True)
    except Exception as exc:
        print("Manifest update warning:", exc)

def is_branding_stem(stem):
    s = stem.lower()
    exact = {
        "logo", "app_logo", "applogo", "app_icon", "appicon", "ic_logo", "ic_app",
        "brand_logo", "header_logo", "title_logo", "nav_logo", "launcher_icon",
        "splash_logo", "brand", "favicon"
    }
    if s in exact:
        return True
    tokens = ("app_logo", "app_icon", "appicon", "ic_logo", "ic_app_icon", "brand_logo", "header_logo", "title_logo")
    return any(t in s for t in tokens)

def apply_icon(res_dir, icon_path, fg_path, bg_path):
    fg_src = fg_path if (fg_path and os.path.isfile(fg_path)) else icon_path
    bg_src = bg_path if (bg_path and os.path.isfile(bg_path)) else ""

    # Remove Android 13 monochrome/v33 or plain anydpi overrides so our v26 adaptive icon always wins
    for stale_dir in ("mipmap-anydpi-v33", "mipmap-anydpi"):
        sp = os.path.join(res_dir, stale_dir)
        if os.path.isdir(sp):
            shutil.rmtree(sp, ignore_errors=True)

    # Remove stale ZipForge color or old drawable assets to avoid duplicate resource errors
    for old_rel in (
        os.path.join("drawable", "ic_zipforge_fg.png"),
        os.path.join("drawable", "ic_zipforge_bg.png"),
        os.path.join("values", "zipforge_ic_bg.xml"),
    ):
        old_p = os.path.join(res_dir, old_rel)
        if os.path.exists(old_p):
            os.remove(old_p)

    sizes = {
        "mipmap-mdpi": 48,
        "mipmap-hdpi": 72,
        "mipmap-xhdpi": 96,
        "mipmap-xxhdpi": 144,
        "mipmap-xxxhdpi": 192,
    }
    for folder, px in sizes.items():
        mdir = os.path.join(res_dir, folder)
        os.makedirs(mdir, exist_ok=True)
        for fname in list(os.listdir(mdir)):
            low = fname.lower()
            if low.startswith("ic_launcher") and (low.endswith(".webp") or low.endswith(".xml") or low.endswith(".jpg")):
                os.remove(os.path.join(mdir, fname))
        resize_image(icon_path, os.path.join(mdir, "ic_launcher.png"), px, px)
        create_round_mipmap(icon_path, os.path.join(mdir, "ic_launcher_round.png"), px)

    nodpi_dir = os.path.join(res_dir, "drawable-nodpi")
    os.makedirs(nodpi_dir, exist_ok=True)
    fg_dst = os.path.join(nodpi_dir, "ic_zipforge_fg.png")
    resize_image(fg_src, fg_dst, 432, 432)

    if bg_src:
        bg_dst = os.path.join(nodpi_dir, "ic_zipforge_bg.png")
        resize_image(bg_src, bg_dst, 432, 432)
        bg_ref = "@drawable/ic_zipforge_bg"
    else:
        values_dir = os.path.join(res_dir, "values")
        os.makedirs(values_dir, exist_ok=True)
        with open(os.path.join(values_dir, "zipforge_ic_bg.xml"), "w", encoding="utf-8") as f:
            f.write('<?xml version="1.0" encoding="utf-8"?>\n<resources>\n  <color name="zipforge_ic_bg">#0B0F17</color>\n</resources>\n')
        bg_ref = "@color/zipforge_ic_bg"

    anydpi = os.path.join(res_dir, "mipmap-anydpi-v26")
    os.makedirs(anydpi, exist_ok=True)
    adaptive_xml = (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">\n'
        f'  <background android:drawable="{bg_ref}"/>\n'
        '  <foreground android:drawable="@drawable/ic_zipforge_fg"/>\n'
        '</adaptive-icon>\n'
    )
    for name in ("ic_launcher.xml", "ic_launcher_round.xml"):
        with open(os.path.join(anydpi, name), "w", encoding="utf-8") as f:
            f.write(adaptive_xml)

    # Also update existing in-app drawable/mipmap logo & splash assets inside res/
    for root, _, files in os.walk(res_dir):
        rel_root = os.path.relpath(root, res_dir).replace("\\", "/")
        for fname in files:
            fpath = os.path.join(root, fname)
            if rel_root == "drawable-nodpi" and fname in ("ic_zipforge_fg.png", "ic_zipforge_bg.png"):
                continue
            stem, ext = os.path.splitext(fname)
            if ext.lower() not in IMAGE_EXTS:
                continue
            low_stem = stem.lower()
            orig = get_image_size(fpath)
            w, h = orig if orig else (432, 432)
            if low_stem == "ic_launcher_foreground":
                resize_image(fg_src, fpath, w, h)
            elif low_stem == "ic_launcher_background" and bg_src:
                resize_image(bg_src, fpath, w, h)
            elif "splash" in low_stem or low_stem == "launch_background":
                create_splash_image(icon_path, bg_src, fpath, w, h)
            elif is_branding_stem(low_stem):
                resize_image(icon_path, fpath, w, h)

def is_web_branding_file(fname):
    low = fname.lower()
    stem, ext = os.path.splitext(low)
    if ext not in IMAGE_EXTS + (".ico", ".svg"):
        return False
    if ext == ".svg":
        return stem in {"logo", "app-logo", "app_logo", "applogo", "app-icon", "app_icon", "appicon", "favicon", "brand-logo", "header-logo"}
    if stem.startswith((
        "favicon", "apple-touch-icon", "android-chrome", "mstile", "pwa-",
        "maskable", "app_icon", "app-icon", "appicon", "logo", "brand-logo",
        "brand_logo", "header-logo", "header_logo", "splash"
    )):
        return True
    if re.match(r"^icon[-_]\d+", stem):
        return True
    return False

def apply_web_and_flutter_logos(icon_path, fg_path, bg_path):
    bg_src = bg_path if (bg_path and os.path.isfile(bg_path)) else ""
    with open(icon_path, "rb") as f:
        icon_b64 = base64.b64encode(f.read()).decode("ascii")
    svg_wrapper = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512">'
        f'<image href="data:image/png;base64,{icon_b64}" width="512" height="512" preserveAspectRatio="xMidYMid slice"/>'
        '</svg>\n'
    )

    for root, dirs, files in os.walk("."):
        norm_root = root.replace("\\", "/")
        dirs[:] = [
            d for d in dirs
            if d not in SKIP_DIRS
            and not (d == "build" and not norm_root.endswith("/app/src/main/assets"))
        ]
        # Skip Android build artifacts while allowing Capacitor android/app/src/main/assets/public
        if "/build/" in norm_root and "/src/main/assets/public" not in norm_root:
            continue
        if "/src/main/res" in norm_root:
            continue

        for fname in files:
            if not is_web_branding_file(fname):
                continue
            fpath = os.path.join(root, fname)
            stem, ext = os.path.splitext(fname)
            ext_low = ext.lower()
            if ext_low == ".svg":
                try:
                    with open(fpath, "w", encoding="utf-8") as sf:
                        sf.write(svg_wrapper)
                except Exception:
                    pass
                continue
            orig = get_image_size(fpath)
            default_sz = 48 if ext_low == ".ico" else 256
            w, h = orig if orig else size_from_filename(fname, default_sz, default_sz)
            if "splash" in stem.lower():
                create_splash_image(icon_path, bg_src, fpath, w, h)
            else:
                resize_image(icon_path, fpath, w, h)

def skip_kotlin_string(source, start, tq):
    n = len(source)
    if source[start:start + 3] == tq:
        j = start + 3
        while j < n:
            if source[j:j + 3] == tq:
                return j + 3
            if source[j:j + 2] == "$" + "{":
                j += 2
                bd = 1
                while j < n and bd > 0:
                    if source[j:j + 3] == tq or source[j] in ('"', "'"):
                        j = skip_kotlin_string(source, j, tq)
                        continue
                    if source[j] == "{":
                        bd += 1
                    elif source[j] == "}":
                        bd -= 1
                    j += 1
                continue
            j += 1
        return n
    q = source[start]
    j = start + 1
    while j < n:
        ch = source[j]
        if ch == "\\":
            j += 2
        elif ch == q:
            return j + 1
        elif q == '"' and source[j:j + 2] == "$" + "{":
            j += 2
            bd = 1
            while j < n and bd > 0:
                if source[j:j + 3] == tq or source[j] in ('"', "'"):
                    j = skip_kotlin_string(source, j, tq)
                    continue
                if source[j] == "{":
                    bd += 1
                elif source[j] == "}":
                    bd -= 1
                j += 1
        else:
            j += 1
    return n

def fix_text_single_line_in_kt(source):
    if "singleLine" not in source or "Text" not in source:
        return source
    tq = '"' * 3
    out = []
    i = 0
    n = len(source)
    changed = False

    while i < n:
        ch = source[i]
        # Skip line comments
        if ch == "/" and i + 1 < n and source[i + 1] == "/":
            end = source.find("\n", i)
            if end == -1:
                out.append(source[i:])
                break
            out.append(source[i:end])
            i = end
            continue
        # Skip block comments
        if ch == "/" and i + 1 < n and source[i + 1] == "*":
            end = source.find("*/", i + 2)
            if end == -1:
                out.append(source[i:])
                break
            out.append(source[i:end + 2])
            i = end + 2
            continue
        # Skip triple-quoted strings, double-quoted template strings, and char literals
        if source[i:i + 3] == tq or ch in ('"', "'"):
            j = skip_kotlin_string(source, i, tq)
            out.append(source[i:j])
            i = j
            continue

        # Match exact identifier Text( ... ) or BasicText( ... )
        matched_len = 0
        if source.startswith("BasicText", i):
            matched_len = 9
        elif source.startswith("Text", i):
            matched_len = 4

        if matched_len > 0:
            prev_ok = (i == 0) or (not (source[i - 1].isalnum() or source[i - 1] == "_"))
            j = i + matched_len
            if prev_ok and (j >= n or not (source[j].isalnum() or source[j] == "_")):
                k = j
                while k < n and source[k].isspace():
                    k += 1
                if k < n and source[k] == "(":
                    # Partition args into [(is_top_code, text)] segments
                    depth_p = 1
                    depth_b = 0
                    depth_s = 0
                    pos = k + 1
                    segments = []
                    top_start = pos
                    nest_start = -1
                    while pos < n and depth_p > 0:
                        is_top = (depth_p == 1 and depth_b == 0 and depth_s == 0)
                        c = source[pos]
                        if c == "/" and pos + 1 < n and source[pos + 1] == "/":
                            if is_top and pos > top_start:
                                segments.append((True, source[top_start:pos]))
                            end = source.find("\n", pos)
                            end_pos = n if end == -1 else end
                            if is_top:
                                segments.append((False, source[pos:end_pos]))
                                top_start = end_pos
                            pos = end_pos
                            continue
                        if c == "/" and pos + 1 < n and source[pos + 1] == "*":
                            if is_top and pos > top_start:
                                segments.append((True, source[top_start:pos]))
                            end = source.find("*/", pos + 2)
                            end_pos = n if end == -1 else end + 2
                            if is_top:
                                segments.append((False, source[pos:end_pos]))
                                top_start = end_pos
                            pos = end_pos
                            continue
                        if source[pos:pos + 3] == tq or c in ('"', "'"):
                            if is_top and pos > top_start:
                                segments.append((True, source[top_start:pos]))
                            str_start = pos
                            pos = skip_kotlin_string(source, pos, tq)
                            if is_top:
                                segments.append((False, source[str_start:pos]))
                                top_start = pos
                            continue
                        if c in ("(", "{", "["):
                            if is_top:
                                if pos > top_start:
                                    segments.append((True, source[top_start:pos]))
                                nest_start = pos
                            if c == "(":
                                depth_p += 1
                            elif c == "{":
                                depth_b += 1
                            else:
                                depth_s += 1
                        elif c in (")", "}", "]"):
                            if c == ")":
                                depth_p -= 1
                            elif c == "}":
                                depth_b = max(0, depth_b - 1)
                            else:
                                depth_s = max(0, depth_s - 1)
                            if depth_p == 0:
                                if top_start < pos and nest_start == -1:
                                    segments.append((True, source[top_start:pos]))
                                pos += 1
                                break
                            if depth_p == 1 and depth_b == 0 and depth_s == 0 and nest_start != -1:
                                nested_fixed = fix_text_single_line_in_kt(source[nest_start:pos + 1])
                                segments.append((False, nested_fixed))
                                nest_start = -1
                                top_start = pos + 1
                        pos += 1

                    if depth_p == 0:
                        top_code = "".join(seg for is_t, seg in segments if is_t)
                        if re.search(r"\bsingleLine\s*=", top_code):
                            has_max_lines = bool(re.search(r"\bmaxLines\s*=", top_code))
                            new_segments = []
                            for is_t, seg in segments:
                                if not is_t:
                                    new_segments.append(seg)
                                    continue
                                updated = seg
                                if has_max_lines:
                                    updated = re.sub(r",\s*\bsingleLine\s*=\s*[^,)\r\n]+", "", updated)
                                    updated = re.sub(r"\bsingleLine\s*=\s*[^,)\r\n]+\s*,\s*", "", updated)
                                    updated = re.sub(r"\bsingleLine\s*=\s*[^,)\r\n]+", "", updated)
                                else:
                                    updated = re.sub(r"\bsingleLine\s*=\s*true\b", "maxLines = 1", updated)
                                    updated = re.sub(r",\s*\bsingleLine\s*=\s*false\b", "", updated)
                                    updated = re.sub(r"\bsingleLine\s*=\s*false\s*,\s*", "", updated)
                                    updated = re.sub(r"\bsingleLine\s*=\s*false\b", "", updated)
                                    updated = re.sub(
                                        r"\bsingleLine\s*=\s*([^,)\r\n]+)",
                                        lambda m: "maxLines = if (" + m.group(1).strip() + ") 1 else Int.MAX_VALUE",
                                        updated,
                                    )
                                new_segments.append(updated)
                            new_block = "".join(new_segments)
                        else:
                            new_block = "".join(seg for _, seg in segments)
                        orig_block = source[k + 1:pos - 1]
                        if new_block != orig_block:
                            changed = True
                            out.append(source[i:k + 1])
                            out.append(new_block)
                            out.append(")")
                            i = pos
                            continue
        out.append(ch)
        i += 1
    return "".join(out) if changed else source

def sanitize_common_compose_typos():
    for root, dirs, files in os.walk("."):
        norm_root = root.replace("\\", "/")
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS and d != "build"]
        if "/build/" in norm_root:
            continue
        for fname in files:
            if not fname.endswith(".kt"):
                continue
            fpath = os.path.join(root, fname)
            try:
                with open(fpath, "r", encoding="utf-8") as f:
                    orig = f.read()
                fixed = fix_text_single_line_in_kt(orig)
                if fixed != orig:
                    with open(fpath, "w", encoding="utf-8") as f:
                        f.write(fixed)
                    print(f"Auto-fixed Text(singleLine=...) in {fpath}")
            except Exception:
                pass

def find_project_logo():
    # Only used when the user did not provide a custom
    # logo. Exported projects (AI Studio, web templates)
    # carry their logo as a web asset — a logo.png in the
    # project root, public/ or assets/ — never as Android
    # mipmaps, so without this search the built APK falls
    # back to the template's default icon. The best
    # branding image found becomes the launcher icon.
    best = None
    best_score = -1
    for root, dirs, files in os.walk("."):
        norm_root = root.replace("\\", "/")
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS and d != "build"]
        if "/src/main/res" in norm_root:
            continue
        depth = norm_root.count("/")
        for fname in files:
            stem, ext = os.path.splitext(fname)
            if ext.lower() not in (".png", ".jpg", ".jpeg", ".webp"):
                continue
            if not is_web_branding_file(fname):
                continue
            fpath = os.path.join(root, fname)
            score = 100 - depth * 10
            low = fname.lower()
            if "512" in low or "android-chrome" in low:
                score += 40
            if stem.lower() in ("logo", "icon"):
                score += 30
            size = get_image_size(fpath)
            if size:
                score += min(size[0], 512) // 16
                if size[0] < 96 or size[1] < 96:
                    score -= 50
            if score > best_score:
                best_score = score
                best = fpath
    return best


def manifest_has_real_icon(mf, res_dir):
    # True when the manifest already points at an icon
    # resource that actually exists in res/ — a proper
    # native icon is never overridden by an auto-detected
    # web logo.
    try:
        with open(mf, "r", encoding="utf-8", errors="ignore") as f:
            txt = f.read()
    except Exception:
        return False
    m = re.search(r'android:icon="@(mipmap|drawable)/([A-Za-z0-9_]+)"', txt)
    if not m:
        return False
    typ, name = m.group(1), m.group(2)
    for root, _, files in os.walk(res_dir):
        if not os.path.basename(root).startswith(typ):
            continue
        for fn in files:
            stem, ext = os.path.splitext(fn)
            if stem == name and ext.lower() in (".png", ".webp", ".jpg", ".jpeg", ".xml"):
                return True
    return False


FLUTTER_MIN_GRADLE = (9, 3, 1)
FLUTTER_TARGET_GRADLE = "9.5.0"
FLUTTER_MIN_AGP = (9, 1, 1)
FLUTTER_TARGET_AGP = "9.3.1"
FLUTTER_MIN_KOTLIN = (2, 4, 10)
FLUTTER_TARGET_KOTLIN = "2.4.20"

def _ver_tuple(s):
    parts = []
    for chunk in str(s).split("."):
        digits = ""
        for ch in chunk:
            if ch.isdigit():
                digits += ch
            else:
                break
        parts.append(int(digits) if digits else 0)
    while len(parts) < 3:
        parts.append(0)
    return tuple(parts[:3])

def _bump_plugin_version(txt, plugin_ids, minimum, target):
    # Handles both Kotlin DSL:  id("x") version "1.2.3"
    # and Groovy DSL:           id 'x' version '1.2.3'
    # plus legacy classpath:   classpath 'x:1.2.3' / classpath("x:1.2.3")
    for pid in plugin_ids:
        pat = re.compile(r"(id\s*\(?\s*[\"']" + re.escape(pid) + r"[\"']\s*\)?\s*version\s*[\"'])([0-9][0-9A-Za-z.\-]*)[\"']")
        m = pat.search(txt)
        if m and _ver_tuple(m.group(2)) < minimum:
            txt = txt[:m.start(2)] + target + txt[m.end(2):]
            return txt, True
        pat2 = re.compile(r"(classpath\s*\(?\s*[\"']" + re.escape(pid) + r":)([0-9][0-9A-Za-z.\-]*)[\"']")
        m2 = pat2.search(txt)
        if m2 and _ver_tuple(m2.group(2)) < minimum:
            txt = txt[:m2.start(2)] + target + txt[m2.end(2):]
            return txt, True
    return txt, False

def align_flutter_toolchain():
    # The CI installs the LATEST stable Flutter, whose flutter-gradle-plugin
    # refuses old project toolchains ("Your project's Gradle version (8.7.0)
    # is lower than Flutter's minimum supported version of 9.3.1"). Most
    # uploaded Flutter projects are older templates, so align the three
    # version pins (Gradle wrapper, AGP, Kotlin plugin) to the current
    # Flutter template values BEFORE the first build attempt instead of
    # discovering them one failed attempt at a time.
    if not os.path.isfile("pubspec.yaml"):
        return
    android_dir = "android"
    if not os.path.isdir(android_dir):
        return
    # 1. Gradle wrapper
    wp = os.path.join(android_dir, "gradle", "wrapper", "gradle-wrapper.properties")
    if os.path.isfile(wp):
        try:
            with open(wp, "r", encoding="utf-8", errors="ignore") as f:
                wtxt = f.read()
            m = re.search(r"gradle-([0-9][0-9A-Za-z.\-]*?)-(bin|all)\.zip", wtxt)
            if m and _ver_tuple(m.group(1)) < FLUTTER_MIN_GRADLE:
                wtxt = wtxt[:m.start(1)] + FLUTTER_TARGET_GRADLE + wtxt[m.end(1):]
                with open(wp, "w", encoding="utf-8") as f:
                    f.write(wtxt)
                print("ZipForge: aligned Gradle wrapper " + m.group(1) + " -> " + FLUTTER_TARGET_GRADLE + " (Flutter minimum)")
        except Exception:
            pass
    # 2. AGP + Kotlin plugin pins (settings first, then legacy root build file)
    for cand in (os.path.join(android_dir, "settings.gradle.kts"),
                 os.path.join(android_dir, "settings.gradle"),
                 os.path.join(android_dir, "build.gradle"),
                 os.path.join(android_dir, "build.gradle.kts")):
        if not os.path.isfile(cand):
            continue
        try:
            with open(cand, "r", encoding="utf-8", errors="ignore") as f:
                ctxt = f.read()
        except Exception:
            continue
        ctxt, did_agp = _bump_plugin_version(ctxt, ("com.android.application", "com.android.tools.build:gradle"), FLUTTER_MIN_AGP, FLUTTER_TARGET_AGP)
        if did_agp:
            print("ZipForge: aligned Android Gradle Plugin -> " + FLUTTER_TARGET_AGP + " in " + cand)
        ctxt, did_k = _bump_plugin_version(ctxt, ("org.jetbrains.kotlin.android", "org.jetbrains.kotlin:kotlin-gradle-plugin"), FLUTTER_MIN_KOTLIN, FLUTTER_TARGET_KOTLIN)
        if did_k:
            print("ZipForge: aligned Kotlin Gradle Plugin -> " + FLUTTER_TARGET_KOTLIN + " in " + cand)
        if did_agp or did_k:
            try:
                with open(cand, "w", encoding="utf-8") as f:
                    f.write(ctxt)
            except Exception:
                pass
    # Legacy ext.kotlin_version in the root build file
    root_bg = os.path.join(android_dir, "build.gradle")
    if os.path.isfile(root_bg):
        try:
            with open(root_bg, "r", encoding="utf-8", errors="ignore") as f:
                rtxt = f.read()
            m = re.search(r"(kotlin_version\s*=\s*[\"'])([0-9][0-9A-Za-z.\-]*)[\"']", rtxt)
            if m and _ver_tuple(m.group(2)) < FLUTTER_MIN_KOTLIN:
                rtxt = rtxt[:m.start(2)] + FLUTTER_TARGET_KOTLIN + rtxt[m.end(2):]
                with open(root_bg, "w", encoding="utf-8") as f:
                    f.write(rtxt)
                print("ZipForge: aligned ext.kotlin_version -> " + FLUTTER_TARGET_KOTLIN)
        except Exception:
            pass
    # 3. AGP 9 turns on built-in Kotlin + the new DSL by default, which
    # breaks projects still applying the kotlin-android plugin. Flutter's
    # own current templates ship both opt-outs; add whichever is missing.
    props_path = os.path.join(android_dir, "gradle.properties")
    try:
        ptxt = ""
        if os.path.isfile(props_path):
            with open(props_path, "r", encoding="utf-8", errors="ignore") as f:
                ptxt = f.read()
        add = ""
        if "android.builtInKotlin" not in ptxt:
            add += "android.builtInKotlin=false\n"
        if "android.newDsl" not in ptxt:
            add += "android.newDsl=false\n"
        if add:
            with open(props_path, "a", encoding="utf-8") as f:
                if ptxt and not ptxt.endswith("\n"):
                    f.write("\n")
                f.write(add)
            print("ZipForge: added AGP 9 opt-out flags to android/gradle.properties")
    except Exception:
        pass

TEXT_FILE_EXTS = {".gradle", ".kts", ".properties", ".yaml", ".yml", ".kt", ".java", ".xml", ".dart", ".json", ".toml", ".txt", ".md"}

def normalize_stray_line_endings():
    # Some project generators write text files where a newline + the next
    # line's first letter got fused into a single escape byte (\r or \t),
    # joining two statements onto one line and mangling the next token.
    # A lone \r (not part of \r\n) is never a legitimate line ending in
    # these file types on any modern toolchain — turn it back into a real
    # newline so Gradle sees the statement structure the author intended.
    # (The eaten letter itself is restored by the auto-heal identifier
    # rule if the build still trips over the shortened token.)
    for root, dirs, files in os.walk("."):
        dirs[:] = [d for d in dirs if d not in {".git", ".gradle", "build", "node_modules", ".zipforge", ".dart_tool"}]
        for fn in files:
            if os.path.splitext(fn)[1].lower() not in TEXT_FILE_EXTS:
                continue
            fp = os.path.join(root, fn)
            try:
                with open(fp, "rb") as f:
                    data = f.read()
            except Exception:
                continue
            if b"\r" not in data:
                continue
            fixed = data.replace(b"\r\n", b"\n").replace(b"\r", b"\n")
            if fixed != data:
                try:
                    with open(fp, "wb") as f:
                        f.write(fixed)
                    print("ZipForge: normalized stray CR line endings in " + fp)
                except Exception:
                    pass

def ensure_manifest_permissions(manifest_paths):
    # Some Android APIs refuse to run unless the manifest declares a
    # normal-level permission, and generated projects routinely forget it:
    # an AuraWall build shipped without SET_WALLPAPER, so its Set button
    # failed on the phone with a SecurityException even though the app
    # itself was fine. When the code provably uses such an API, add the
    # matching permission to the app manifest before building. The rule
    # set stays deliberately tiny and evidence-based: a permission is
    # only added when the API that requires it is right there in the
    # project's own sources.
    uses_wallpaper_manager = False
    for root, dirs, files in os.walk("."):
        dirs[:] = [d for d in dirs if d not in {".git", ".gradle", "build", "node_modules", ".zipforge", ".dart_tool"}]
        for fn in files:
            if os.path.splitext(fn)[1].lower() not in {".kt", ".java"}:
                continue
            try:
                with open(os.path.join(root, fn), "r", encoding="utf-8", errors="ignore") as f:
                    src = f.read()
            except Exception:
                continue
            if "WallpaperManager" in src:
                uses_wallpaper_manager = True
    if not uses_wallpaper_manager:
        return
    for mf in manifest_paths:
        try:
            with open(mf, "r", encoding="utf-8", errors="ignore") as f:
                txt = f.read()
        except Exception:
            continue
        if "android.permission.SET_WALLPAPER" in txt:
            continue
        m = re.search(r"<manifest\b[^>]*>", txt)
        if not m:
            continue
        insert = '\n    <uses-permission android:name="android.permission.SET_WALLPAPER" />'
        txt = txt[:m.end()] + insert + txt[m.end():]
        try:
            with open(mf, "w", encoding="utf-8") as f:
                f.write(txt)
            print("ZipForge: added missing android.permission.SET_WALLPAPER to " + mf + " (project code uses WallpaperManager)")
        except Exception:
            pass

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--app-name", required=True)
    p.add_argument("--version-name", default="1.0.0")
    p.add_argument("--version-code", default="1")
    p.add_argument("--icon-path", default="")
    p.add_argument("--fg-path", default="")
    p.add_argument("--bg-path", default="")
    args = p.parse_args()

    sanitize_common_compose_typos()
    normalize_stray_line_endings()
    align_flutter_toolchain()

    has_icon = bool(args.icon_path) and os.path.isfile(args.icon_path)
    auto_icon = ""
    if not has_icon:
        auto_icon = find_project_logo() or ""
        if auto_icon:
            print("Auto-detected project logo:", auto_icon)
    if os.path.isfile("pubspec.yaml"):
        with open("pubspec.yaml", "r", encoding="utf-8") as f:
            txt = f.read()
        new_ver = f"version: {args.version_name}+{args.version_code}"
        if re.search(r"^version:\s*.*$", txt, re.MULTILINE):
            txt = re.sub(r"^version:\s*.*$", new_ver, txt, count=1, flags=re.MULTILINE)
        else:
            txt += "\n" + new_ver + "\n"
        with open("pubspec.yaml", "w", encoding="utf-8") as f:
            f.write(txt)

    manifest_candidates = []
    for root, _, files in os.walk("."):
        norm_root = root.replace("\\", "/")
        if "/build/" in norm_root or norm_root.startswith("./build"):
            continue
        if "AndroidManifest.xml" in files and ("src/main" in norm_root):
            manifest_candidates.append(os.path.join(root, "AndroidManifest.xml"))

    app_manifests = []
    for mf in manifest_candidates:
        norm_mf = mf.replace("\\", "/").lstrip("./")
        try:
            with open(mf, "r", encoding="utf-8", errors="ignore") as f:
                mf_txt = f.read()
        except Exception:
            mf_txt = ""
        is_launcher = "android.intent.action.MAIN" in mf_txt or "android.intent.category.LAUNCHER" in mf_txt
        is_app_module = norm_mf == "app/src/main/AndroidManifest.xml" or norm_mf == "src/main/AndroidManifest.xml" or norm_mf.endswith("/app/src/main/AndroidManifest.xml")
        if is_launcher or is_app_module:
            app_manifests.append(mf)

    target_manifests = app_manifests if app_manifests else manifest_candidates[:1]
    ensure_manifest_permissions(target_manifests)
    for mf in target_manifests:
        main_dir = os.path.dirname(mf)
        res_dir = os.path.join(main_dir, "res")
        update_strings_xml(res_dir, args.app_name)
        icon_here = has_icon
        icon_path_here = args.icon_path
        if not icon_here and auto_icon and \
                not manifest_has_real_icon(mf, res_dir):
            icon_here = True
            icon_path_here = auto_icon
        update_manifest(mf, icon_here)
        apply_safe_area_fix(main_dir)
        if icon_here:
            apply_icon(res_dir, icon_path_here, args.fg_path, args.bg_path)

    if has_icon:
        apply_web_and_flutter_logos(args.icon_path, args.fg_path, args.bg_path)
    elif auto_icon:
        apply_web_and_flutter_logos(auto_icon, "", "")

if __name__ == "__main__":
    main()
