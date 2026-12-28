import time, threading, urllib.request, urllib.parse, json, base64
import flet as ft

def make_base_url(h):
    h = h.strip().rstrip("/")
    if h.startswith("http://") or h.startswith("https://"):
        return h
    proto = "http" if (h.startswith("192.168.") or h.startswith("10.") or h.startswith("127.")) else "https"
    return f"{proto}://{h}"

def main(page: ft.Page):
    page.title = "J.A.R.V.I.S. Mobile"
    page.theme_mode = ft.ThemeMode.DARK
    page.bgcolor = "#090b10"
    page.padding = ft.padding.only(left=12, right=12, top=36, bottom=12)
    page.scroll = ft.ScrollMode.AUTO

    saved_host = page.client_storage.get("host") or "192.168.1.53:8765"
    saved_pin = page.client_storage.get("pin") or "jarvis777"

    host_tf = ft.TextField(
        label="Адрес ПК (Wi-Fi или KeenDNS для 4G)",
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

    status_txt = ft.Text("Статус: ожидание связи с ПК...", color="#94a3b8", size=12, weight=ft.FontWeight.BOLD)
    selected_cam = {"id": 2}
    live_running = {"on": True}
    last_chat_hash = {"val": ""}

    blank_b64 = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNkYAAAAAYAAjCB0C8AAAAASUVORK5CYII="
    cam_img = ft.Image(
        src_base64=blank_b64,
        gapless_playback=True,
        width=600,
        height=220,
        fit=ft.ImageFit.CONTAIN,
        border_radius=8
    )

    chat_col = ft.Column(spacing=6, scroll=ft.ScrollMode.AUTO, height=180)
    chat_box = ft.Container(
        content=chat_col,
        bgcolor="#0d111a",
        border=ft.border.all(1, "#1e293b"),
        border_radius=8,
        padding=8,
    )

    def send_cmd(act, extra=""):
        h = host_tf.value.strip()
        p = pin_tf.value.strip()
        page.client_storage.set("host", h)
        page.client_storage.set("pin", p)
        def _bg():
            try:
                url = f"{make_base_url(h)}/cmd?pin={urllib.parse.quote(p)}&act={act}{extra}"
                urllib.request.urlopen(url, timeout=4).read()
                status_txt.value = f"Команда выполнена: {act}"
                status_txt.color = "#22c55e"
            except Exception as e:
                status_txt.value = f"Нет связи с ПК: {e}"
                status_txt.color = "#ef4444"
            try: page.update()
            except Exception: pass
        threading.Thread(target=_bg, daemon=True).start()

    settings_box = ft.Container(
        visible=False,
        bgcolor="#111827",
        border=ft.border.all(1, "#38bdf8"),
        border_radius=8,
        padding=10,
        content=ft.Column([
            ft.Text("НАСТРОЙКИ ПОДКЛЮЧЕНИЯ (WI-FI / 4G)", size=12, weight=ft.FontWeight.BOLD, color="#38bdf8"),
            host_tf,
            pin_tf,
            ft.ElevatedButton("СОХРАНИТЬ И ПРОВЕРИТЬ СВЯЗЬ", bgcolor="#0284c7", color="white", width=400, on_click=lambda e: (setattr(settings_box, "visible", False), send_cmd("cam2_on")))
        ], spacing=8)
    )

    def toggle_settings(e):
        settings_box.visible = not settings_box.visible
        page.update()

    def switch_cam(cid):
        selected_cam["id"] = cid
        btn_c1.bgcolor = "#0284c7" if cid == 1 else "#1e293b"
        btn_c2.bgcolor = "#0284c7" if cid == 2 else "#1e293b"
        page.update()

    btn_c1 = ft.ElevatedButton("КАМЕРА 1 (ДВОР)", bgcolor="#1e293b", color="white", expand=True, on_click=lambda e: switch_cam(1))
    btn_c2 = ft.ElevatedButton("КАМЕРА 2 (ДОМ)", bgcolor="#0284c7", color="white", expand=True, on_click=lambda e: switch_cam(2))

    ai_tf = ft.TextField(hint_text="Написать J.A.R.V.I.S...", bgcolor="#111827", expand=True, text_size=13, on_submit=lambda e: ask_ai(e))
    def ask_ai(e):
        q = ai_tf.value.strip()
        if q:
            chat_col.controls.append(ft.Text(f"Вы: {q}", color="#e2e8f0", size=13, weight=ft.FontWeight.BOLD))
            chat_col.controls.append(ft.Text("J.A.R.V.I.S.: думаю над ответом...", color="#64748b", size=12, italic=True))
            ai_tf.value = ""
            page.update()
            send_cmd("ask", "&q=" + urllib.parse.quote(q))

    def live_loop():
        tick = 0
        while live_running["on"]:
            h = host_tf.value.strip()
            p = pin_tf.value.strip()
            cid = selected_cam["id"]
            if h and p:
                try:
                    img_url = f"{make_base_url(h)}/cam{cid}.jpg?pin={urllib.parse.quote(p)}"
                    jpg_bytes = urllib.request.urlopen(img_url, timeout=2.0).read()
                    if jpg_bytes:
                        cam_img.src_base64 = base64.b64encode(jpg_bytes).decode("ascii")
                        cam_img.update()
                except Exception:
                    pass

                if tick % 4 == 0:
                    try:
                        st_url = f"{make_base_url(h)}/status?pin={urllib.parse.quote(p)}"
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

                        msgs = st.get("chat", [])
                        c_hash = json.dumps(msgs, ensure_ascii=False)
                        if c_hash != last_chat_hash["val"]:
                            last_chat_hash["val"] = c_hash
                            chat_col.controls.clear()
                            if not msgs:
                                chat_col.controls.append(ft.Text("Чат с домашним J.A.R.V.I.S. готов. Напишите вопрос ниже.", color="#64748b", size=12))
                            for m in msgs:
                                is_ai = (m.get("role") == "JARVIS")
                                prefix = "J.A.R.V.I.S.:" if is_ai else "Вы:"
                                col = "#38bdf8" if is_ai else "#e2e8f0"
                                chat_col.controls.append(ft.Text(f"{prefix} {m.get('text', '')}", color=col, size=13, selectable=True))
                            chat_col.update()
                    except Exception:
                        status_txt.value = "Ожидание ответа от ПК..."
                        status_txt.color = "#f59e0b"
                    try: status_txt.update()
                    except Exception: pass
            tick += 1
            time.sleep(0.18)

    header_row = ft.Row([
        ft.Text("J.A.R.V.I.S. // ПУЛЬТ", size=17, weight=ft.FontWeight.BOLD, color="#38bdf8", expand=True),
        ft.IconButton(icon=ft.Icons.SETTINGS, icon_color="#94a3b8", tooltip="Адрес ПК / 4G и PIN", on_click=toggle_settings)
    ])

    page.add(
        header_row,
        settings_box,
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
        ft.Text("ЧАТ С ДОМАШНИМ J.A.R.V.I.S.", size=11, weight=ft.FontWeight.BOLD, color="#94a3b8"),
        chat_box,
        ft.Row([ai_tf, ft.IconButton(icon=ft.Icons.SEND, icon_color="#38bdf8", on_click=ask_ai)]),
    )
    threading.Thread(target=live_loop, daemon=True).start()

ft.app(target=main)