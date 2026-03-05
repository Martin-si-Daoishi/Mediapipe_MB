from pyfbsdk import *
import threading, socket, time, math, queue
from queue import Queue

sys = FBSystem()

player = FBPlayerControl()
cmd_queue = Queue()
is_recording = False
c_frame = 0

# 删除Story相关的变量
current_take = None

# 确保所有模型的属性被设置为可动画
for model in FBSystem().Scene.Components:
    for prop_name in ["Lcl Translation", "Lcl Rotation"]:
        prop = model.PropertyList.Find(prop_name)
        if prop:
            prop.SetAnimated(True)

# ------------------ UDP 接收 ------------------
running = True
sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
sock.setblocking(False)
sock.bind(('127.0.0.1', 5005))

sock1 = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
sock1.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
sock1.setblocking(False)
sock1.bind(('127.0.0.1', 5006))

last_recv_time = time.time()
TIMEOUT = 5.0
last_vectors = None


# ------------------ 工具函数 ------------------
def clamp(x, a, b): return max(a, min(b, x))


def normalize(v):
    x, y, z = v
    L = (x * x + y * y + z * z) ** 0.5
    if L < 1e-8: return (0, 0, 0)
    return (x / L, y / L, z / L)


def dot(a, b): return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def cross(a, b): return (
    a[1] * b[2] - a[2] * b[1],
    a[2] * b[0] - a[0] * b[2],
    a[0] * b[1] - a[1] * b[0]
)


def mat_vec(A, v):
    return (A[0][0] * v[0] + A[0][1] * v[1] + A[0][2] * v[2],
            A[1][0] * v[0] + A[1][1] * v[1] + A[1][2] * v[2],
            A[2][0] * v[0] + A[2][1] * v[1] + A[2][2] * v[2])


def euler_xyz_to_mat(rx_deg, ry_deg, rz_deg):
    rx = math.radians(rx_deg);
    ry = math.radians(ry_deg);
    rz = math.radians(rz_deg)
    cx, sx = math.cos(rx), math.sin(rx)
    cy, sy = math.cos(ry), math.sin(ry)
    cz, sz = math.cos(rz), math.sin(rz)
    r00 = cy * cz;
    r01 = -cy * sz;
    r02 = sy
    r10 = sx * sy * cz + cx * sz;
    r11 = -sx * sy * sz + cx * cz;
    r12 = -sx * cy
    r20 = -cx * sy * cz + sx * sz;
    r21 = cx * sy * sz + sx * cz;
    r22 = cx * cy
    return [[r00, r01, r02], [r10, r11, r12], [r20, r21, r22]]


def mat_to_euler_xyz(R):
    r00, r01, r02 = R[0]
    r10, r11, r12 = R[1]
    r20, r21, r22 = R[2]
    if abs(r02) < 1.0:
        y = math.asin(r02)
        x = math.atan2(-r12, r22)
        z = math.atan2(-r01, r00)
    else:
        y = math.copysign(math.pi / 2, r02)
        x = math.atan2(r21, r11)
        z = 0.0
    return (math.degrees(x), math.degrees(y), math.degrees(z))


# -------- 四元数工具 --------
def normalize_quaternion(q):
    w, x, y, z = q
    L = (w * w + x * x + y * y + z * z) ** 0.5
    return (w / L, x / L, y / L, z / L)


def quaternion_multiply(q1, q2):
    w1, x1, y1, z1 = q1
    w2, x2, y2, z2 = q2
    return (
        w1 * w2 - x1 * x2 - y1 * y2 - z1 * z2,
        w1 * x2 + x1 * w2 + y1 * z2 - z1 * y2,
        w1 * y2 - x1 * z2 + y1 * w2 + z1 * x2,
        w1 * z2 + x1 * y2 - y1 * x2 + z1 * w2
    )


def quaternion_from_axis_angle(axis, angle):
    ax, ay, az = normalize(axis)
    s = math.sin(angle / 2)
    return (math.cos(angle / 2), ax * s, ay * s, az * s)


def quaternion_to_matrix(q):
    w, x, y, z = q
    return [
        [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
        [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
        [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]
    ]


def quaternion_to_euler(q):
    w, x, y, z = q
    test = 2 * (w * y - z * x)
    if abs(test) < 0.999999:
        rx = math.atan2(2 * (w * x + y * z), 1 - 2 * (x * x + y * y))
        ry = math.asin(test)
        rz = math.atan2(2 * (w * z + x * y), 1 - 2 * (y * y + z * z))
    else:
        ry = math.copysign(math.pi / 2, test)
        rx = math.atan2(x * z + w * y, 0.5 - w * w - x * x)
        rz = 0
    return (math.degrees(rx), math.degrees(ry), math.degrees(rz))


def euler_to_quaternion(rx, ry, rz):
    cx, sx = math.cos(rx / 2), math.sin(rx / 2)
    cy, sy = math.cos(ry / 2), math.sin(ry / 2)
    cz, sz = math.cos(rz / 2), math.sin(rz / 2)
    w = cx * cy * cz + sx * sy * sz
    x = sx * cy * cz - cx * sy * sz
    y = cx * sy * cz + sx * cy * sz
    z = cx * cy * sz - sx * sy * cz
    return (w, x, y, z)


# -------- 纯函数核心 --------
def compute_point_at_multi_axis(target_dirs, local_axes, initial_euler=(0, 0, 0)):
    rx, ry, rz = initial_euler
    current_quat = euler_to_quaternion(
        math.radians(rx), math.radians(ry), math.radians(rz)
    )
    current_mat = euler_xyz_to_mat(rx, ry, rz)

    for target_dir, local_axis in zip(target_dirs, local_axes):
        if local_axis.upper() == 'X':
            local_dir = (1, 0, 0)
        elif local_axis.upper() == 'Z':
            local_dir = (0, 0, 1)
        else:
            local_dir = (0, 1, 0)

        v0 = normalize(mat_vec(current_mat, local_dir))
        v1 = normalize(target_dir)
        d = clamp(dot(v0, v1), -1.0, 1.0)

        if abs(d - 1.0) < 1e-6: continue
        if abs(d + 1.0) < 1e-6:
            axis = normalize(cross(v0, (1, 0, 0))) if abs(v0[0]) < 0.9 else normalize(cross(v0, (0, 1, 0)))
            angle = math.pi
        else:
            axis = normalize(cross(v0, v1))
            angle = math.acos(d)

        q_delta = quaternion_from_axis_angle(axis, angle)
        current_quat = quaternion_multiply(q_delta, current_quat)
        current_quat = normalize_quaternion(current_quat)
        current_mat = quaternion_to_matrix(current_quat)

    return quaternion_to_euler(current_quat)


# -------- One Euro Filter --------
class OneEuroFilter:
    def __init__(self, freq=60, mincutoff=1.0, beta=0.0, dcutoff=1.0):
        self.freq = freq
        self.mincutoff = mincutoff
        self.beta = beta
        self.dcutoff = dcutoff

        self.x_prev = None
        self.dx_prev = None
        self.last_time = None

    def alpha(self, cutoff):
        tau = 1.0 / (2 * math.pi * cutoff)
        te = 1.0 / self.freq
        return 1.0 / (1.0 + tau / te)

    def filter(self, x, t=None):
        if self.x_prev is None:
            self.x_prev = x
            return x

        # 时间差
        if t is not None and self.last_time is not None:
            te = t - self.last_time
            if te > 0:
                self.freq = 1.0 / te
        self.last_time = t

        # 处理向量
        if isinstance(x, (tuple, list)):
            dx = [(xi - xi_prev) * self.freq for xi, xi_prev in zip(x, self.x_prev)]
        else:
            dx = (x - self.x_prev) * self.freq

        # 滤波导数
        if self.dx_prev is None:
            dx_hat = dx
        else:
            alpha_d = self.alpha(self.dcutoff)
            if isinstance(dx, list):
                dx_hat = [alpha_d * dxi + (1 - alpha_d) * dxi_prev for dxi, dxi_prev in zip(dx, self.dx_prev)]
            else:
                dx_hat = alpha_d * dx + (1 - alpha_d) * self.dx_prev
        self.dx_prev = dx_hat

        # 计算自适应截止频率
        if isinstance(dx_hat, list):
            magnitude = math.sqrt(sum(d * d for d in dx_hat))
        else:
            magnitude = abs(dx_hat)
        cutoff = self.mincutoff + self.beta * magnitude

        # 滤波输入
        alpha_x = self.alpha(cutoff)
        if isinstance(x, (tuple, list)):
            x_hat = [alpha_x * xi + (1 - alpha_x) * xi_prev for xi, xi_prev in zip(x, self.x_prev)]
        else:
            x_hat = alpha_x * x + (1 - alpha_x) * self.x_prev
        self.x_prev = x_hat

        return tuple(x_hat) if isinstance(x, (tuple, list)) else x_hat


fr = 30
minc = 2
be = 0.05

head_y_filter = OneEuroFilter(freq=fr, mincutoff=minc, beta=be)
head_z_filter = OneEuroFilter(freq=fr, mincutoff=minc, beta=be)
spine_y_filter = OneEuroFilter(freq=fr, mincutoff=minc, beta=be)
spine_z_filter = OneEuroFilter(freq=fr, mincutoff=minc, beta=be)
hips_filter = OneEuroFilter(freq=fr, mincutoff=minc, beta=be)
left_arm_filter = OneEuroFilter(freq=fr, mincutoff=minc, beta=be)
right_arm_filter = OneEuroFilter(freq=fr, mincutoff=minc, beta=be)
left_elbow_filter = OneEuroFilter(freq=fr, mincutoff=minc, beta=be)
right_elbow_filter = OneEuroFilter(freq=fr, mincutoff=minc, beta=be)
left_ankle_filter = OneEuroFilter(freq=fr, mincutoff=minc, beta=be)
right_ankle_filter = OneEuroFilter(freq=fr, mincutoff=minc, beta=be)
left_leg_filter = OneEuroFilter(freq=fr, mincutoff=minc, beta=be)
right_leg_filter = OneEuroFilter(freq=fr, mincutoff=minc, beta=be)
left_knee_filter = OneEuroFilter(freq=fr, mincutoff=minc, beta=be)
right_knee_filter = OneEuroFilter(freq=fr, mincutoff=minc, beta=be)


# 信号监听线程
def udp_listener():
    while True:
        try:
            data, addr = sock1.recvfrom(1024)
            cmd_queue.put(data.decode().strip().upper())
        except BlockingIOError:
            pass
        time.sleep(0.01)


t = threading.Thread(target=udp_listener, daemon=True)
t.start()


# 直接K帧录制函数
def set_keyframe(model):
    global c_frame
    if model is None:
        return

    current_time = FBTime(0, 0, 0, c_frame)
    local_rot = FBVector3d()
    model.GetVector(local_rot, FBModelTransformationType.kModelRotation, False)
    rotation_node_x = model.Rotation.GetAnimationNode().Nodes[0]  # x轴
    rotation_node_y = model.Rotation.GetAnimationNode().Nodes[1]  # y轴
    rotation_node_z = model.Rotation.GetAnimationNode().Nodes[2]  # z轴

    rotation_node_x.KeyAdd(current_time, local_rot[0])
    rotation_node_y.KeyAdd(current_time, local_rot[1])
    rotation_node_z.KeyAdd(current_time, local_rot[2])


def start_record():
    global is_recording

    is_recording = True
    FBSystem().CurrentTake.RecordMode = True

    # 确保所有骨骼属性已设置为可动画
    bone_names = ["Head", "Spine", "Hips", "Left arm", "Right arm",
                  "Left elbow", "Right elbow", "Left leg", "Right leg",
                  "Left knee", "Right knee", "Left ankle", "Right ankle"]

    for bone_name in bone_names:
        bone = FBFindModelByLabelName(bone_name)
        if bone:
            for prop_name in ["Lcl Rotation"]:
                prop = bone.PropertyList.Find(prop_name)
                if prop:
                    prop.SetAnimated(True)

    print("🎬 开始直接K帧录制")


def stop_record_and_export(filepath=None):
    global is_recording

    if not is_recording:
        print("⚠️ 当前未在录制。")
        return

    is_recording = False
    FBSystem().CurrentTake.RecordMode = False

    try:
        # 设置文件路径
        import os
        if not filepath:
            filepath = "C:/Users/hongs/Desktop/MBtest/record_result/recorded_animation.fbx"

        directory = os.path.dirname(filepath)
        if directory and not os.path.exists(directory):
            os.makedirs(directory)
            print(f"📁 创建目录: {directory}")

        # 保存文件
        app = FBApplication()

        # Motion File Export，参数就是导出的路径
        # 支持 .fbx, .trc, .bvh, .amc, .htr, .c3d, .mrm 等格式
        app.FileExport(filepath)

    except Exception as e:
        print(f"❌ 保存 FBX 失败: {e}")

    print("⏹️ 录制已停止")


# ------------------ 主循环 ------------------
def on_idle(control, event):
    global last_vectors, last_recv_time, running, is_recording, c_frame

    # UDP 接收
    for _ in range(10):
        try:
            data, addr = sock.recvfrom(65536)
        except BlockingIOError:
            break
        nums = [float(x) for x in data.decode().strip().split(',') if x]
        if len(nums) % 3 == 0:
            vectors = [nums[i:i + 3] for i in range(0, len(nums), 3)]
            last_vectors = [v[:] for v in vectors]
            last_recv_time = time.time()
        elif last_vectors is not None:
            vectors = last_vectors
        else:
            continue

        # 头部控制
        v_y = head_y_filter.filter(vectors[14], time.time())
        v_z = head_z_filter.filter(vectors[13], time.time())
        ex, ey, ez = compute_point_at_multi_axis(
            [v_y, v_z],
            ['Y', 'Z'],
            (0, 0, 0)
        )
        head = FBFindModelByLabelName("Head")
        if head:
            head.SetVector(FBVector3d(ex, ey, ez), FBModelTransformationType.kModelRotation, True)
            if is_recording:
                set_keyframe(head)

        v_y = spine_y_filter.filter(vectors[1], time.time())
        v_z = spine_z_filter.filter(vectors[0], time.time())
        ex, ey, ez = compute_point_at_multi_axis(
            [v_y, v_z],
            ['Y', 'Z'],
            (0, 0, 0)
        )
        spine = FBFindModelByLabelName("Spine")
        if spine:
            spine.SetVector(FBVector3d(ex, ey, ez), FBModelTransformationType.kModelRotation, True)
            if is_recording:
                set_keyframe(spine)

        if len(vectors) > 12:
            v_fore_r = hips_filter.filter(vectors[2], time.time())
            ex, ey, ez = compute_point_at_multi_axis([v_fore_r], ['X'], (0, 0, 0))
            hips = FBFindModelByLabelName("Hips")
            if hips:
                hips.SetVector(FBVector3d(ex, ey, ez), FBModelTransformationType.kModelRotation, True)
                if is_recording:
                    set_keyframe(hips)

        # 右上臂
        if len(vectors) > 6:
            v_upper_l = left_arm_filter.filter(vectors[4], time.time())
            ex, ey, ez = compute_point_at_multi_axis([v_upper_l], ['Y'], (0, 0, 0))
            left_arm = FBFindModelByLabelName("Left arm")
            if left_arm:
                left_arm.SetVector(FBVector3d(ex, ey, ez), FBModelTransformationType.kModelRotation, True)
                if is_recording:
                    set_keyframe(left_arm)

        # 左上臂
        if len(vectors) > 6:
            v_upper_r = right_arm_filter.filter(vectors[3], time.time())
            ex, ey, ez = compute_point_at_multi_axis([v_upper_r], ['Y'], (0, 0, 0))
            right_arm = FBFindModelByLabelName("Right arm")
            if right_arm:
                right_arm.SetVector(FBVector3d(ex, ey, ez), FBModelTransformationType.kModelRotation, True)
                if is_recording:
                    set_keyframe(right_arm)

        # 右前臂
        if len(vectors) > 6:
            v_fore_l = left_elbow_filter.filter(vectors[6], time.time())
            ex, ey, ez = compute_point_at_multi_axis([v_fore_l], ['Y'], (0, 0, 0))
            left_fore = FBFindModelByLabelName("Left elbow")
            if left_fore:
                left_fore.SetVector(FBVector3d(ex, ey, ez), FBModelTransformationType.kModelRotation, True)
                if is_recording:
                    set_keyframe(left_fore)

        # 左前臂
        if len(vectors) > 6:
            v_fore_r = right_elbow_filter.filter(vectors[5], time.time())
            ex, ey, ez = compute_point_at_multi_axis([v_fore_r], ['Y'], (0, 0, 0))
            right_fore = FBFindModelByLabelName("Right elbow")
            if right_fore:
                right_fore.SetVector(FBVector3d(ex, ey, ez), FBModelTransformationType.kModelRotation, True)
                if is_recording:
                    set_keyframe(right_fore)

        # 右大腿
        if len(vectors) > 12:
            v_fore_r = left_leg_filter.filter(vectors[8], time.time())
            ex, ey, ez = compute_point_at_multi_axis([v_fore_r], ['Y'], (0, 0, 0))
            left_leg = FBFindModelByLabelName("Left leg")
            if left_leg:
                left_leg.SetVector(FBVector3d(ex, ey, ez), FBModelTransformationType.kModelRotation, True)
                if is_recording:
                    set_keyframe(left_leg)

        # 左大腿
        if len(vectors) > 12:
            v_fore_r = right_leg_filter.filter(vectors[7], time.time())
            ex, ey, ez = compute_point_at_multi_axis([v_fore_r], ['Y'], (0, 0, 0))
            right_leg = FBFindModelByLabelName("Right leg")
            if right_leg:
                right_leg.SetVector(FBVector3d(ex, ey, ez), FBModelTransformationType.kModelRotation, True)
                if is_recording:
                    set_keyframe(right_leg)

        # 右小腿
        if len(vectors) > 12:
            v_fore_r = left_knee_filter.filter(vectors[10], time.time())
            ex, ey, ez = compute_point_at_multi_axis([v_fore_r], ['Y'], (0, 0, 0))
            left_knee = FBFindModelByLabelName("Left knee")
            if left_knee:
                left_knee.SetVector(FBVector3d(ex, ey, ez), FBModelTransformationType.kModelRotation, True)
                if is_recording:
                    set_keyframe(left_knee)

        # 左小腿
        if len(vectors) > 12:
            v_fore_r = right_knee_filter.filter(vectors[9], time.time())
            ex, ey, ez = compute_point_at_multi_axis([v_fore_r], ['Y'], (0, 0, 0))
            right_knee = FBFindModelByLabelName("Right knee")
            if right_knee:
                right_knee.SetVector(FBVector3d(ex, ey, ez), FBModelTransformationType.kModelRotation, True)
                if is_recording:
                    set_keyframe(right_knee)

        # 右脚踝
        if len(vectors) > 12:
            v_fore_r = left_ankle_filter.filter(vectors[12], time.time())
            ex, ey, ez = compute_point_at_multi_axis([v_fore_r], ['Y'], (0, 0, 0))
            left_ankle = FBFindModelByLabelName("Left ankle")
            if left_ankle:
                left_ankle.SetVector(FBVector3d(ex, ey, ez), FBModelTransformationType.kModelRotation, True)
                if is_recording:
                    set_keyframe(left_ankle)

        # 左脚踝
        if len(vectors) > 12:
            v_fore_r = right_ankle_filter.filter(vectors[11], time.time())
            ex, ey, ez = compute_point_at_multi_axis([v_fore_r], ['Y'], (0, 0, 0))
            right_ankle = FBFindModelByLabelName("Right ankle")
            if right_ankle:
                right_ankle.SetVector(FBVector3d(ex, ey, ez), FBModelTransformationType.kModelRotation, True)
                if is_recording:
                    set_keyframe(right_ankle)

        if is_recording:
            c_frame += 1
    # 录制开关
    # 先收控制指令
    while not cmd_queue.empty():
        cmd = cmd_queue.get()
        if cmd == "K":
            start_record()
        elif cmd == "T":
            stop_record_and_export("C:/Users/hongs/Desktop/MBtest/record_result/recorded.fbx")

    # 超时停止
    if time.time() - last_recv_time > TIMEOUT:
        print("⏳ 超过", TIMEOUT, "秒无数据 → 停止")
        running = False
        stop_receiver()


def stop_receiver():
    global sock
    try:
        sys.OnUIIdle.Remove(on_idle)
    except:
        pass
    try:
        if sock: sock.close(); sock = None
    except:
        pass
    print("🛑 UDP receiver stopped.")


def startup_check(control, event):
    print("Here到了")
    sock.sendto("Done".encode('utf-8'), ('127.0.0.1', 5007))
    try:
        # 非阻塞获取命令；如果没有命令会抛 queue.Empty
        cmd = cmd_queue.get_nowait()
    except queue.Empty:
        return  # 没有命令就什么也不做

    print("startup_check: 收到命令 ->", cmd)

    try:
        app = FBApplication()
        app.FileOpen(cmd)  # 在主线程安全调用
        print("已打开文件:", cmd)
    except Exception as e:
        print("打开 FBX 失败:", e)
        # 如果失败可选择不注册主回调，或者继续等待下一个命令
        return

    # 确认目标存在，比如 head，然后注册主回调并移除自己
    head = FBFindModelByLabelName("Head")
    if head:
        try:
            sys.OnUIIdle.Add(on_idle)
            sys.OnUIIdle.Remove(startup_check)# 主逻辑回调（你已有）
            print("主回调 on_idle 已注册")
        except Exception as e:
            print("注册 on_idle 失败:", e)
    else:
        print("Head 模型不存在，仍然注册 on_idle 也可能失败。")

    # 移除这个启动检查回调（只需处理一次）
    try:
        sys.OnUIIdle.Remove(startup_check)
    except Exception:
        pass

sys.OnUIIdle.Add(startup_check)
print("注册完毕")