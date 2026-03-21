import pymem
import pymem.process
import win32gui, win32con
import time, os, math
import imgui
from imgui.integrations.glfw import GlfwRenderer
import glfw
import OpenGL.GL as gl
import requests

WINDOW_WIDTH = 1920
WINDOW_HEIGHT = 1080

# Fetch offsets from cs2-dumper
offsets = requests.get('https://raw.githubusercontent.com/a2x/cs2-dumper/main/output/offsets.json').json()
client_dll = requests.get('https://raw.githubusercontent.com/a2x/cs2-dumper/main/output/client_dll.json').json()

dwEntityList = offsets['client.dll']['dwEntityList']
dwLocalPlayerPawn = offsets['client.dll']['dwLocalPlayerPawn']
dwViewMatrix = offsets['client.dll']['dwViewMatrix']

m_iTeamNum = client_dll['client.dll']['classes']['C_BaseEntity']['fields']['m_iTeamNum']
m_lifeState = client_dll['client.dll']['classes']['C_BaseEntity']['fields']['m_lifeState']
m_iHealth = client_dll['client.dll']['classes']['C_BaseEntity']['fields']['m_iHealth']
m_pGameSceneNode = client_dll['client.dll']['classes']['C_BaseEntity']['fields']['m_pGameSceneNode']
m_modelState = client_dll['client.dll']['classes']['CSkeletonInstance']['fields']['m_modelState']
m_hPlayerPawn = client_dll['client.dll']['classes']['CCSPlayerController']['fields']['m_hPlayerPawn']
m_sSanitizedPlayerName = client_dll['client.dll']['classes']['CCSPlayerController']['fields']['m_sSanitizedPlayerName']
m_iPawnArmor = client_dll['client.dll']['classes']['CCSPlayerController']['fields']['m_iPawnArmor']
m_vecOrigin = client_dll['client.dll']['classes']['CGameSceneNode']['fields']['m_vecOrigin']
m_entitySpottedState = client_dll['client.dll']['classes']['C_CSPlayerPawn']['fields']['m_entitySpottedState']
m_bSpotted = client_dll['client.dll']['classes']['EntitySpottedState_t']['fields']['m_bSpotted']

# CS2 bone connections
BONE_CONNECTIONS = [
    (6, 5), (5, 4), (4, 2), (2, 0),
    (5, 8), (8, 9), (9, 10),
    (5, 13), (13, 14), (14, 15),
    (0, 22), (22, 23), (23, 24),
    (0, 25), (25, 26), (26, 27),
]

# ── Theme Colors ──
THEME_COLORS = [
    (imgui.COLOR_WINDOW_BACKGROUND,        0.06, 0.06, 0.10, 0.96),
    (imgui.COLOR_TITLE_BACKGROUND,         0.08, 0.05, 0.18, 1.00),
    (imgui.COLOR_TITLE_BACKGROUND_ACTIVE,  0.20, 0.10, 0.40, 1.00),
    (imgui.COLOR_TITLE_BACKGROUND_COLLAPSED, 0.06, 0.04, 0.14, 1.00),
    (imgui.COLOR_BORDER,                   0.45, 0.22, 0.80, 0.40),
    (imgui.COLOR_FRAME_BACKGROUND,         0.12, 0.10, 0.20, 1.00),
    (imgui.COLOR_FRAME_BACKGROUND_HOVERED, 0.22, 0.16, 0.34, 1.00),
    (imgui.COLOR_FRAME_BACKGROUND_ACTIVE,  0.32, 0.20, 0.50, 1.00),
    (imgui.COLOR_CHECK_MARK,               0.58, 0.32, 1.00, 1.00),
    (imgui.COLOR_BUTTON,                   0.18, 0.12, 0.32, 1.00),
    (imgui.COLOR_BUTTON_HOVERED,           0.28, 0.18, 0.48, 1.00),
    (imgui.COLOR_BUTTON_ACTIVE,            0.38, 0.25, 0.58, 1.00),
    (imgui.COLOR_HEADER,                   0.16, 0.10, 0.28, 1.00),
    (imgui.COLOR_HEADER_HOVERED,           0.26, 0.16, 0.45, 1.00),
    (imgui.COLOR_HEADER_ACTIVE,            0.34, 0.22, 0.55, 1.00),
    (imgui.COLOR_SEPARATOR,                0.45, 0.22, 0.80, 0.25),
    (imgui.COLOR_TEXT,                     0.92, 0.92, 0.96, 1.00),
    (imgui.COLOR_SCROLLBAR_BACKGROUND,     0.05, 0.05, 0.08, 0.50),
    (imgui.COLOR_SCROLLBAR_GRAB,           0.30, 0.18, 0.55, 1.00),
    (imgui.COLOR_SCROLLBAR_GRAB_HOVERED,   0.40, 0.25, 0.65, 1.00),
    (imgui.COLOR_SCROLLBAR_GRAB_ACTIVE,    0.50, 0.30, 0.78, 1.00),
]


def push_theme():
    for c in THEME_COLORS:
        imgui.push_style_color(c[0], c[1], c[2], c[3], c[4])
    imgui.push_style_var(imgui.STYLE_WINDOW_ROUNDING, 10.0)
    imgui.push_style_var(imgui.STYLE_FRAME_ROUNDING, 5.0)
    imgui.push_style_var(imgui.STYLE_GRAB_ROUNDING, 5.0)
    imgui.push_style_var(imgui.STYLE_SCROLLBAR_ROUNDING, 5.0)
    imgui.push_style_var(imgui.STYLE_WINDOW_BORDER_SIZE, 1.0)
    imgui.push_style_var(imgui.STYLE_WINDOW_PADDING, (16, 16))
    imgui.push_style_var(imgui.STYLE_FRAME_PADDING, (8, 5))
    imgui.push_style_var(imgui.STYLE_ITEM_SPACING, (10, 8))


def pop_theme():
    imgui.pop_style_var(8)
    imgui.pop_style_color(len(THEME_COLORS))


def section_header(draw_list, text):
    imgui.dummy(0, 4)
    imgui.push_style_color(imgui.COLOR_TEXT, 0.58, 0.35, 1.00, 1.00)
    imgui.text(text)
    imgui.pop_style_color()
    cx, cy = imgui.get_cursor_screen_pos()
    avail_w = imgui.get_content_region_available()[0]
    draw_list.add_line(cx, cy, cx + avail_w, cy,
                       imgui.get_color_u32_rgba(0.45, 0.22, 0.80, 0.35), 1.0)
    imgui.dummy(0, 4)


# Toggle settings
show_menu = False
esp_enabled = True
show_box = True
show_health_bar = True
show_skeleton = True
show_snap_lines = False
show_distance = True
show_name = True
show_head_dot = True
show_spotted = True
show_armor = True
insert_was_pressed = False

# Wait for cs2.exe
print("Waiting for cs2.exe...")
while True:
    time.sleep(1)
    try:
        pm = pymem.Pymem("cs2.exe")
        client = pymem.process.module_from_name(pm.process_handle, "client.dll").lpBaseOfDll
        break
    except:
        pass

time.sleep(1)
os.system("cls")


def w2s(mtx, posx, posy, posz, width, height):
    screenW = mtx[12]*posx + mtx[13]*posy + mtx[14]*posz + mtx[15]
    if screenW > 0.001:
        screenX = mtx[0]*posx + mtx[1]*posy + mtx[2]*posz + mtx[3]
        screenY = mtx[4]*posx + mtx[5]*posy + mtx[6]*posz + mtx[7]
        camX = width / 2
        camY = height / 2
        x = camX + (camX * screenX / screenW) // 1
        y = camY - (camY * screenY / screenW) // 1
        return (x, y)
    return None


def get_bone_pos(bone_matrix, index):
    return (
        pm.read_float(bone_matrix + index * 0x20),
        pm.read_float(bone_matrix + index * 0x20 + 0x4),
        pm.read_float(bone_matrix + index * 0x20 + 0x8),
    )


def esp(draw_list):
    if not esp_enabled:
        return

    view_matrix = [pm.read_float(client + dwViewMatrix + i * 4) for i in range(16)]

    local_player = pm.read_longlong(client + dwLocalPlayerPawn)
    try:
        local_team = pm.read_int(local_player + m_iTeamNum)
    except:
        return

    local_pos = None
    if show_distance:
        try:
            local_scene = pm.read_longlong(local_player + m_pGameSceneNode)
            local_pos = (
                pm.read_float(local_scene + m_vecOrigin),
                pm.read_float(local_scene + m_vecOrigin + 4),
                pm.read_float(local_scene + m_vecOrigin + 8),
            )
        except:
            pass

    for i in range(64):
        entity = pm.read_longlong(client + dwEntityList)
        if not entity:
            continue

        list_entry = pm.read_longlong(entity + (8 * ((i & 0x7FFF) >> 9) + 16))
        if not list_entry:
            continue

        entity_controller = pm.read_longlong(list_entry + 120 * (i & 0x1FF))
        if not entity_controller:
            continue

        entity_controller_pawn = pm.read_int(entity_controller + m_hPlayerPawn)
        if not entity_controller_pawn:
            continue

        list_entry = pm.read_longlong(entity + (0x8 * ((entity_controller_pawn & 0x7FFF) >> 9) + 16))
        if not list_entry:
            continue

        entity_pawn = pm.read_longlong(list_entry + 120 * (entity_controller_pawn & 0x1FF))
        if not entity_pawn or entity_pawn == local_player:
            continue

        if pm.read_int(entity_pawn + m_lifeState) != 256:
            continue

        if pm.read_int(entity_pawn + m_iTeamNum) == local_team:
            continue

        # Default: red, spotted: yellow
        color = imgui.get_color_u32_rgba(1, 0, 0, 1)
        if show_spotted:
            try:
                if pm.read_bool(entity_pawn + m_entitySpottedState + m_bSpotted):
                    color = imgui.get_color_u32_rgba(1, 1, 0, 1)
            except:
                pass

        try:
            game_scene = pm.read_longlong(entity_pawn + m_pGameSceneNode)
            bone_matrix = pm.read_longlong(game_scene + m_modelState + 0x80)

            headX, headY, headZ = get_bone_pos(bone_matrix, 6)
            head_pos = w2s(view_matrix, headX, headY, headZ + 8, WINDOW_WIDTH, WINDOW_HEIGHT)

            legZ = pm.read_float(bone_matrix + 28 * 0x20 + 0x8)
            leg_pos = w2s(view_matrix, headX, headY, legZ, WINDOW_WIDTH, WINDOW_HEIGHT)

            if not head_pos or not leg_pos:
                continue

            delta = abs(head_pos[1] - leg_pos[1])
            leftX = head_pos[0] - delta // 3
            rightX = head_pos[0] + delta // 3

            # ── Box ESP ──
            if show_box:
                draw_list.add_line(leftX, leg_pos[1], rightX, leg_pos[1], color, 2.0)
                draw_list.add_line(leftX, leg_pos[1], leftX, head_pos[1], color, 2.0)
                draw_list.add_line(rightX, leg_pos[1], rightX, head_pos[1], color, 2.0)
                draw_list.add_line(leftX, head_pos[1], rightX, head_pos[1], color, 2.0)

            # ── Health Bar ──
            entity_hp = pm.read_int(entity_pawn + m_iHealth)
            if show_health_bar:
                hp_ratio = max(0, min(entity_hp, 100)) / 100.0
                bar_h = delta * hp_ratio
                r = min(1.0, 2.0 * (1.0 - hp_ratio))
                g = min(1.0, 2.0 * hp_ratio)
                hp_color = imgui.get_color_u32_rgba(r, g, 0, 1)
                bar_x = leftX - 7
                draw_list.add_rect_filled(bar_x, head_pos[1], bar_x + 4, leg_pos[1],
                                          imgui.get_color_u32_rgba(0, 0, 0, 0.6))
                draw_list.add_rect_filled(bar_x, leg_pos[1] - bar_h, bar_x + 4,
                                          leg_pos[1], hp_color)
                draw_list.add_text(bar_x - 24, head_pos[1] - 5, hp_color, str(entity_hp))

            # ── Head Dot ──
            if show_head_dot:
                head_screen = w2s(view_matrix, headX, headY, headZ, WINDOW_WIDTH, WINDOW_HEIGHT)
                if head_screen:
                    draw_list.add_circle_filled(head_screen[0], head_screen[1], 4,
                                                imgui.get_color_u32_rgba(1, 0.2, 0.2, 1))

            # ── Skeleton ESP ──
            if show_skeleton:
                skel_color = imgui.get_color_u32_rgba(1, 1, 1, 0.9)
                for b1, b2 in BONE_CONNECTIONS:
                    try:
                        p1 = w2s(view_matrix, *get_bone_pos(bone_matrix, b1),
                                 WINDOW_WIDTH, WINDOW_HEIGHT)
                        p2 = w2s(view_matrix, *get_bone_pos(bone_matrix, b2),
                                 WINDOW_WIDTH, WINDOW_HEIGHT)
                        if p1 and p2:
                            draw_list.add_line(p1[0], p1[1], p2[0], p2[1], skel_color, 1.5)
                    except:
                        continue

            # ── Snap Lines ──
            if show_snap_lines:
                snap_color = imgui.get_color_u32_rgba(0.5, 0.5, 1, 0.6)
                draw_list.add_line(WINDOW_WIDTH / 2, WINDOW_HEIGHT,
                                   leg_pos[0], leg_pos[1], snap_color, 1.0)

            # ── Player Name ──
            if show_name:
                try:
                    name_ptr = pm.read_longlong(entity_controller + m_sSanitizedPlayerName)
                    if name_ptr:
                        name = pm.read_string(name_ptr, 32)
                        draw_list.add_text(head_pos[0] - len(name) * 3, head_pos[1] - 16,
                                           imgui.get_color_u32_rgba(1, 1, 1, 1), name)
                except:
                    pass

            # ── Distance ──
            if show_distance and local_pos:
                try:
                    ex = pm.read_float(game_scene + m_vecOrigin)
                    ey = pm.read_float(game_scene + m_vecOrigin + 4)
                    ez = pm.read_float(game_scene + m_vecOrigin + 8)
                    dist = math.sqrt(
                        (local_pos[0] - ex)**2 +
                        (local_pos[1] - ey)**2 +
                        (local_pos[2] - ez)**2
                    ) / 100
                    dist_text = f"{dist:.0f}m"
                    draw_list.add_text(head_pos[0] - len(dist_text) * 3, leg_pos[1] + 5,
                                       imgui.get_color_u32_rgba(0.75, 0.75, 0.80, 1), dist_text)
                except:
                    pass

            # ── Armor ──
            if show_armor:
                try:
                    armor = pm.read_int(entity_controller + m_iPawnArmor)
                    if armor > 0:
                        draw_list.add_text(rightX + 5, head_pos[1],
                                           imgui.get_color_u32_rgba(0.3, 0.55, 1, 1),
                                           f"A:{armor}")
                except:
                    pass

        except:
            continue


def main():
    global show_menu, insert_was_pressed, esp_enabled
    global show_box, show_health_bar, show_skeleton, show_snap_lines
    global show_distance, show_name, show_head_dot, show_spotted, show_armor

    glfw.init()
    glfw.window_hint(glfw.TRANSPARENT_FRAMEBUFFER, glfw.TRUE)
    glfw.window_hint(glfw.DECORATED, glfw.FALSE)
    glfw.window_hint(glfw.FLOATING, glfw.TRUE)
    window = glfw.create_window(WINDOW_WIDTH, WINDOW_HEIGHT, "overlay", None, None)

    hwnd = glfw.get_win32_window(window)
    style = win32gui.GetWindowLong(hwnd, win32con.GWL_STYLE)
    style &= ~(win32con.WS_CAPTION | win32con.WS_THICKFRAME)
    win32gui.SetWindowLong(hwnd, win32con.GWL_STYLE, style)
    ex_style = win32con.WS_EX_TRANSPARENT | win32con.WS_EX_LAYERED
    win32gui.SetWindowLong(hwnd, win32con.GWL_EXSTYLE, ex_style)
    win32gui.SetLayeredWindowAttributes(hwnd, 0, 255, win32con.LWA_ALPHA)
    win32gui.SetWindowPos(hwnd, win32con.HWND_TOPMOST, 0, 0, WINDOW_WIDTH, WINDOW_HEIGHT,
                          win32con.SWP_NOACTIVATE)

    glfw.make_context_current(window)
    imgui.create_context()
    impl = GlfwRenderer(window)

    while not glfw.window_should_close(window):
        glfw.poll_events()
        impl.process_inputs()
        imgui.new_frame()

        # INSERT key toggle
        if glfw.get_key(window, glfw.KEY_INSERT) == glfw.PRESS:
            if not insert_was_pressed:
                show_menu = not show_menu
                if show_menu:
                    win32gui.SetWindowLong(hwnd, win32con.GWL_EXSTYLE,
                                           win32con.WS_EX_LAYERED)
                else:
                    win32gui.SetWindowLong(hwnd, win32con.GWL_EXSTYLE,
                                           win32con.WS_EX_TRANSPARENT | win32con.WS_EX_LAYERED)
                insert_was_pressed = True
        else:
            insert_was_pressed = False

        # ── ESP Overlay ──
        imgui.set_next_window_size(WINDOW_WIDTH, WINDOW_HEIGHT)
        imgui.set_next_window_position(0, 0)
        imgui.begin("overlay",
                    flags=imgui.WINDOW_NO_TITLE_BAR |
                          imgui.WINDOW_NO_RESIZE |
                          imgui.WINDOW_NO_SCROLLBAR |
                          imgui.WINDOW_NO_COLLAPSE |
                          imgui.WINDOW_NO_BACKGROUND |
                          imgui.WINDOW_NO_MOVE |
                          imgui.WINDOW_NO_MOUSE_INPUTS)

        draw_list = imgui.get_window_draw_list()
        esp(draw_list)
        imgui.end()

        # ── Settings Menu ──
        if show_menu:
            push_theme()

            imgui.set_next_window_size(300, 460, imgui.ONCE)
            imgui.set_next_window_position(50, 50, imgui.ONCE)

            expanded, opened = imgui.begin("  CS2 ESP", True,
                                           flags=imgui.WINDOW_NO_COLLAPSE)
            if not opened:
                show_menu = False
                win32gui.SetWindowLong(hwnd, win32con.GWL_EXSTYLE,
                                       win32con.WS_EX_TRANSPARENT | win32con.WS_EX_LAYERED)

            if expanded:
                menu_draw = imgui.get_window_draw_list()

                # Accent line under title
                cx, cy = imgui.get_cursor_screen_pos()
                avail_w = imgui.get_content_region_available()[0]
                accent = imgui.get_color_u32_rgba(0.58, 0.32, 1.00, 0.70)
                menu_draw.add_rect_filled(cx, cy, cx + avail_w, cy + 2, accent, 2.0)
                imgui.dummy(0, 8)

                # Master toggle
                _, esp_enabled = imgui.checkbox("  ESP Enabled", esp_enabled)

                # ── Visuals ──
                section_header(menu_draw, "  VISUALS")
                imgui.indent(8)
                _, show_box = imgui.checkbox("Box", show_box)
                _, show_skeleton = imgui.checkbox("Skeleton", show_skeleton)
                _, show_head_dot = imgui.checkbox("Head Dot", show_head_dot)
                _, show_snap_lines = imgui.checkbox("Snap Lines", show_snap_lines)
                _, show_spotted = imgui.checkbox("Spotted Color", show_spotted)
                imgui.unindent(8)

                # ── Info ──
                section_header(menu_draw, "  INFORMATION")
                imgui.indent(8)
                _, show_health_bar = imgui.checkbox("Health Bar", show_health_bar)
                _, show_name = imgui.checkbox("Player Name", show_name)
                _, show_distance = imgui.checkbox("Distance", show_distance)
                _, show_armor = imgui.checkbox("Armor", show_armor)
                imgui.unindent(8)

                # Footer
                imgui.dummy(0, 8)
                imgui.separator()
                imgui.dummy(0, 2)
                imgui.push_style_color(imgui.COLOR_TEXT, 0.45, 0.40, 0.55, 1.00)
                imgui.text("  [INSERT] Toggle Menu")
                imgui.pop_style_color()

            imgui.end()
            pop_theme()

        imgui.end_frame()

        gl.glClearColor(0, 0, 0, 0)
        gl.glClear(gl.GL_COLOR_BUFFER_BIT)
        gl.glEnable(gl.GL_BLEND)
        gl.glBlendFunc(gl.GL_SRC_ALPHA, gl.GL_ONE_MINUS_SRC_ALPHA)
        imgui.render()
        impl.render(imgui.get_draw_data())
        glfw.swap_buffers(window)

    impl.shutdown()
    glfw.terminate()


if __name__ == '__main__':
    main()
