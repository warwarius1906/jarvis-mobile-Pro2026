import time, threading, urllib.request, urllib.parse, json, base64
import flet as ft

def main(page: ft.Page):
    page.title = "J.A.R.V.I.S. Mobile"
    page.theme_mode = ft.ThemeMode.DARK
    page.bgcolor = "#090b10"
    page.padding = 12
    page.scroll = ft.ScrollMode.AUTO

    saved_host = page.client_storage.get("host") or "192.168.1.53:8765"
    saved_pin = page.client_storage.get("pin") or "jarvis777"

    host_tf = ft.TextField(
        label="Адрес ПК (IP:8765)",
        value=saved_host,
        bgcolor="#111827",
        border_color="#38bdf8",
        text_size=13,
        on_change=lambda e: page.client_storage.set("host", e.control.value.strip())
    )
    pin_tf = ft.TextField(
        label="PIN-код доступа",
        value=saved_pin,
        password=True,
        can_reveal_password=True,
        bgcolor="#111827",
        border_color="#38bdf8",
        text_size=13,
        on_change=lambda e: page.client_storage.set("pin", e.control.value.strip())
    )

    status_txt = ft.Text("Статус: ожидание связи с ПК...", color="#94a3b8", size=13, weight=ft.FontWeight.BOLD)
    selected_cam = {"id": 2}
    live_running = {"on": True}

    # Прозрачный стартовый пиксель + gapless_playback=True полностью убирают мигание
    blank_b64 = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNkYAAAAAYAAjCB0C8AAAAASUVORK5CYII="
    cam_img = ft.Image(
        src_base64=blank_b64,
        gapless_playback=True,
        width=600,
        height=240,
        fit=ft.ImageFit.CONTAIN,
        border_radius=8
    )

    def send_cmd(act, extra=""):
        h = host_tf.value.strip()
        p = pin_tf.value.strip()
        page.client_storage.set("host", h)
        page.client_storage.set("pin", p)
        def _bg():
            try:
                url = f"http://{h}/cmd?pin={urllib.parse.quote(p)}&act={act}{extra}"
                urllib.request.urlopen(url, timeout=4).read()
                status_txt.value = f"Команда выполнена: {act}"
                status_txt.color = "#22c55e"
            except Exception as e:
                status_txt.value = f"Нет связи с ПК: {e}"
                status_txt.color = "#ef4444"
            page.update()
        threading.Thread(target=_bg, daemon=True).start()

    def switch_cam(cid):
        selected_cam["id"] = cid
        btn_c1.bgcolor = "#0284c7" if cid == 1 else "#1e293b"
        btn_c2.bgcolor = "#0284c7" if cid == 2 else "#1e293b"
        page.update()

    btn_c1 = ft.ElevatedButton("КАМЕРА 1 (ДВОР)", bgcolor="#1e293b", color="white", expand=True, on_click=lambda e: switch_cam(1))
    btn_c2 = ft.ElevatedButton("КАМЕРА 2 (ДОМ)", bgcolor="#0284c7", color="white", expand=True, on_click=lambda e: switch_cam(2))

    ai_tf = ft.TextField(hint_text="Вопрос для домашнего J.A.R.V.I.S. (ИИ)...", bgcolor="#111827", expand=True, text_size=13)
    def ask_ai(e):
        q = ai_tf.value.strip()
        if q:
            send_cmd("ask", "&q=" + urllib.parse.quote(q))
            ai_tf.value = ""
            page.update()

    def live_loop():
        tick = 0
        while live_running["on"]:
            h = host_tf.value.strip()
            p = pin_tf.value.strip()
            cid = selected_cam["id"]
            if h and p:
                try:
                    img_url = f"http://{h}/cam{cid}.jpg?pin={urllib.parse.quote(p)}"
                    jpg_bytes = urllib.request.urlopen(img_url, timeout=2.0).read()
                    if jpg_bytes:
                        cam_img.src_base64 = base64.b64encode(jpg_bytes).decode("ascii")
                        cam_img.update()
                except Exception:
                    pass

                if tick % 4 == 0:
                    try:
                        st_url = f"http://{h}/status?pin={urllib.parse.quote(p)}"
                        raw = urllib.request.urlopen(st_url, timeout=2.0).read().decode("utf-8")
                        st = json.loads(raw)
                        g_str = "ВКЛ" if st.get("guard") else "ВЫКЛ"
                        b_cnt = st.get("boxes1", 0) + st.get("boxes2", 0)
                        if b_cnt > 0:
                            status_txt.value = f"ТРЕВОГА! Целей в кадре: {b_cnt} | Охрана: {g_str}"
                            status_txt.color = "#ef4444"
                        else:
                            status_txt.value = f"ПК В СЕТИ | Охрана: {g_str} | Периметр чист"
                            status_txt.color = "#22c55e"
                    except Exception:
                        status_txt.value = "Ожидание ответа от ПК (проверьте Wi-Fi)..."
                        status_txt.color = "#f59e0b"
                    try: status_txt.update()
                    except Exception: pass
            tick += 1
            time.sleep(0.18)

    btn_connect = ft.ElevatedButton(
        "ПОДКЛЮЧИТЬ К ПК",
        bgcolor="#0284c7",
        color="white",
        width=400,
        on_click=lambda e: send_cmd("cam2_on")
    )

    page.add(
        ft.Text("J.A.R.V.I.S. // МОБИЛЬНЫЙ ПУЛЬТ", size=18, weight=ft.FontWeight.BOLD, color="#38bdf8"),
        status_txt,
        ft.Row([btn_c1, btn_c2]),
        ft.Container(content=cam_img, bgcolor="#05070a", border=ft.border.all(1, "#1e293b"), border_radius=8, padding=4, alignment=ft.alignment.center),
        ft.Row([
            ft.ElevatedButton("ОХРАНА ВКЛ", bgcolor="#059669", color="white", expand=True, on_click=lambda e: send_cmd("guard_on")),
            ft.ElevatedButton("ОХРАНА ВЫКЛ", bgcolor="#dc2626", color="white", expand=True, on_click=lambda e: send_cmd("guard_off")),
        ]),
        ft.Row([
            ft.ElevatedButton("Кам 1 ВКЛ", bgcolor="#1e293b", color="white", expand=True, on_click=lambda e: send_cmd("cam1_on")),
            ft.ElevatedButton("Кам 2 ВКЛ", bgcolor="#1e293b", color="white", expand=True, on_click=lambda e: send_cmd("cam2_on")),
        ]),
        ft.Row([ai_tf, ft.IconButton(icon=ft.Icons.SEND, icon_color="#38bdf8", on_click=ask_ai)]),
        ft.Divider(color="#1e293b"),
        host_tf,
        pin_tf,
        btn_connect
    )
    threading.Thread(target=live_loop, daemon=True).start()

ft.app(target=main)