#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
2026年跨年烟花秀 - 全屏自动播放优化版（含音效+字体文件）
"""

import pygame
import math
import random
import os

# ==================== 颜色和文字 ====================
COLORS = [
    (255,105,180), (255,182,193), (186,85,211), (147,112,219),
    (255,215,0), (255,223,186), (255,99,71), (220,20,60),
    (0,255,255), (127,255,212), (255,140,0), (255,20,147),
]

def load_messages():
    """从配置文件加载祝福语"""
    messages = []  # [(text, is_friend), ...]
    config_file = "messages.txt"
    
    try:
        if os.path.exists(config_file):
            with open(config_file, 'r', encoding='utf-8') as f:
                for line in f:
                    line = line.strip()
                    # 跳过空行和注释
                    if line and not line.startswith('#'):
                        # 检查是否是朋友祝福
                        if line.startswith('[friend]'):
                            text = line[8:]  # 去掉[friend]前缀
                            messages.append((text, True))
                        else:
                            messages.append((line, False))
    except Exception as e:
        print(f"读取配置文件失败: {e}")
    
    # 如果没有读取到任何消息，使用默认值
    if not messages:
        messages = [
            ("2026", False), 
            ("新年快乐", False), 
            ("HAPPY NEW YEAR", False),
            ("唯爱永恒", False),
        ]
    
    return messages

TEXT_LIST = load_messages()

# ==================== 从字体渲染获取点阵 ====================
class TextRenderer:
    """使用字体文件将文字转换为粒子点阵"""
    
    def __init__(self):
        self.cn_font = None
        self.en_font = None
        self._init_fonts()
    
    def _init_fonts(self):
        """初始化字体"""
        try:
            # 中文字体 - 更大的字号
            cn_path = os.path.join("fonts", "china.ttf")
            if os.path.exists(cn_path):
                self.cn_font = pygame.font.Font(cn_path, 72)
            
            # 英文字体 - 更大的字号
            en_path = os.path.join("fonts", "english.otf")
            if os.path.exists(en_path):
                self.en_font = pygame.font.Font(en_path, 72)
            
            # 备用字体
            if not self.cn_font:
                self.cn_font = pygame.font.SysFont('simhei', 72)
            if not self.en_font:
                self.en_font = pygame.font.SysFont('arial', 72)
        except Exception as e:
            print(f"字体加载失败: {e}")
            self.cn_font = pygame.font.Font(None, 72)
            self.en_font = pygame.font.Font(None, 72)
    
    def get_text_points(self, text, spacing=3):
        """
        将文字渲染为点阵坐标
        
        Args:
            text: 要渲染的文字
            spacing: 采样间隔（越小点越密）
        
        Returns:
            点坐标列表 [(x, y), ...]
        """
        points = []
        
        # 判断是否包含中文
        has_chinese = any('\u4e00' <= ch <= '\u9fff' for ch in text)
        font = self.cn_font if has_chinese else self.en_font
        
        try:
            # 渲染文字到surface（黑色背景，白色文字）
            surf = font.render(text, True, (255, 255, 255), (0, 0, 0))
            width, height = surf.get_size()
            
            # 锁定surface以加速像素访问
            surf.lock()
            
            # 采样像素点
            for y in range(0, height, spacing):
                for x in range(0, width, spacing):
                    try:
                        color = surf.get_at((x, y))
                        # 检测白色像素（文字部分）- RGB任一通道大于100即为文字
                        if color[0] > 100 or color[1] > 100 or color[2] > 100:
                            points.append((x, y))
                    except:
                        pass
            
            surf.unlock()
            
        except Exception as e:
            print(f"文字渲染失败: {e}")
        
        return points


# ==================== 粒子类 ====================
class Particle:
    __slots__ = ['x','y','vx','vy','color','life','maxlife','size','gravity','trail']
    
    def __init__(self, x, y, vx, vy, color, life=100, size=3, gravity=0.1):
        self.x, self.y = x, y
        self.vx, self.vy = vx, vy
        self.color = color
        self.life = life
        self.maxlife = life
        self.size = size
        self.gravity = gravity
        self.trail = []
    
    def update(self):
        if len(self.trail) < 4:
            self.trail.append((self.x, self.y))
        else:
            self.trail.pop(0)
            self.trail.append((self.x, self.y))
        
        self.vy += self.gravity
        self.vx *= 0.98
        self.vy *= 0.98
        self.x += self.vx
        self.y += self.vy
        self.life -= 1
        return self.life > 0
    
    def draw(self, surf):
        ratio = self.life / self.maxlife
        r = int(self.color[0] * ratio)
        g = int(self.color[1] * ratio)
        b = int(self.color[2] * ratio)
        sz = max(1, int(self.size * ratio))
        
        # 拖尾
        for i, p in enumerate(self.trail):
            tr = (i+1) / len(self.trail) * 0.4
            tc = (int(self.color[0]*tr), int(self.color[1]*tr), int(self.color[2]*tr))
            pygame.draw.circle(surf, tc, (int(p[0]), int(p[1])), max(1, sz//2))
        
        # 主体
        if sz > 0:
            pygame.draw.circle(surf, (r,g,b), (int(self.x), int(self.y)), sz)


# ==================== 烟花类 ====================
class Firework:
    def __init__(self, x, sw, sh, text_renderer, ftype="normal", text=None, color=None, snd_launch=None, snd_explode=None):
        self.sw = sw
        self.sh = sh
        self.text_renderer = text_renderer
        self.x = x
        self.y = sh
        self.vy = random.uniform(-14, -10) * (sh / 800)
        self.vx = random.uniform(-0.3, 0.3)
        self.ftype = ftype
        self.text = text
        self.color = color or random.choice(COLORS)
        self.exploded = False
        self.particles = []
        self.target_y = random.uniform(sh * 0.15, sh * 0.35)
        self.trail = []
        self.snd_launch = snd_launch
        self.snd_explode = snd_explode
        
        # 播放发射音效
        if self.snd_launch and random.random() < 0.3:
            try:
                self.snd_launch.play()
            except:
                pass
    
    def update(self):
        if not self.exploded:
            self.trail.append((self.x, self.y))
            if len(self.trail) > 15:
                self.trail.pop(0)
            
            self.vy += 0.12
            self.y += self.vy
            self.x += self.vx
            
            if self.y <= self.target_y or self.vy >= 0:
                self.explode()
            return True
        else:
            self.particles = [p for p in self.particles if p.update()]
            return len(self.particles) > 0
    
    def explode(self):
        self.exploded = True
        if self.snd_explode:
            try:
                self.snd_explode.play()
            except:
                pass
        
        if self.ftype == "heart":
            self._heart()
        elif self.ftype == "text":
            self._text()
        else:
            self._normal()
    
    def _normal(self):
        for _ in range(random.randint(50, 70)):
            ang = random.uniform(0, 2*math.pi)
            spd = random.uniform(2, 7)
            vx = math.cos(ang) * spd
            vy = math.sin(ang) * spd
            c = self._vary(self.color)
            self.particles.append(Particle(self.x, self.y, vx, vy, c, 
                life=random.randint(50,80), size=random.uniform(2,3.5), gravity=0.12))
    
    def _heart(self):
        for i in range(80):
            t = (i/80) * 2 * math.pi
            hx = 16 * (math.sin(t)**3)
            hy = -(13*math.cos(t) - 5*math.cos(2*t) - 2*math.cos(3*t) - math.cos(4*t))
            scale = random.uniform(4, 5.5) * (self.sh/800)
            hx *= scale
            hy *= scale
            dist = math.sqrt(hx*hx + hy*hy)
            if dist > 0:
                vx = hx/dist * random.uniform(0.5, 1.2)
                vy = hy/dist * random.uniform(0.5, 1.2)
            else:
                vx, vy = 0, 0
            hc = [(255,105,180),(255,20,147),(255,182,193),(220,20,60)]
            self.particles.append(Particle(self.x+hx*0.15, self.y+hy*0.15, vx, vy,
                random.choice(hc), life=random.randint(70,100), size=random.uniform(2.5,3.5), gravity=0.05))
    
    def _text(self):
        """使用字体渲染文字烟花"""
        if not self.text:
            self._normal()
            return
        
        # 从字体获取点阵，间隔稍大减少粒子数量
        pts = self.text_renderer.get_text_points(self.text, spacing=4)
        if not pts:
            self._normal()
            return
        
        # 计算边界并居中
        minx = min(p[0] for p in pts)
        maxx = max(p[0] for p in pts)
        miny = min(p[1] for p in pts)
        maxy = max(p[1] for p in pts)
        cx = (minx + maxx) / 2
        cy = (miny + maxy) / 2
        
        # 缩放比例
        tw = maxx - minx
        scale = min(10, 600 / max(tw, 1)) * (self.sh / 800)
        
        # 根据传入的颜色决定色调
        # 判断是否是红火色系（R通道高，G通道低）
        is_red_fire = self.color[0] > 200 and self.color[1] < 150
        
        if is_red_fire:
            # 红红火火的喜庆色调
            base_colors = [
                (255, 50, 50),    # 大红
                (255, 100, 50),   # 橙红
                (255, 180, 0),    # 金黄
                (255, 215, 0),    # 金色
                (255, 80, 80),    # 亮红
                (255, 150, 50),   # 橙金
            ]
        else:
            # 随机色调
            base_colors = [
                (255, 215, 0),    # 金色
                (255, 150, 180),  # 粉色
                (100, 220, 255),  # 天蓝
                (180, 150, 255),  # 淡紫
                (100, 255, 200),  # 青绿
                (255, 200, 100),  # 橙黄
            ]
        main_color = random.choice(base_colors)
        
        for px, py in pts:
            rx = (px - cx) * scale + random.uniform(-0.5, 0.5)
            ry = (py - cy) * scale + random.uniform(-0.5, 0.5)
            dist = math.sqrt(rx*rx + ry*ry)
            if dist > 0:
                vx = rx/dist * random.uniform(0.01, 0.06)
                vy = ry/dist * random.uniform(0.01, 0.06)
            else:
                vx, vy = 0, 0
            
            # 在主色调基础上轻微变化
            c = self._vary(main_color, 25)
            
            self.particles.append(Particle(self.x+rx, self.y+ry, vx, vy, c,
                life=random.randint(180, 240), size=random.uniform(3, 4.5), gravity=0.006))
    
    def _vary(self, c, amt=35):
        return (
            max(0, min(255, c[0] + random.randint(-amt, amt))),
            max(0, min(255, c[1] + random.randint(-amt, amt))),
            max(0, min(255, c[2] + random.randint(-amt, amt)))
        )
    
    def draw(self, surf):
        if not self.exploded:
            for i, p in enumerate(self.trail):
                ratio = (i+1) / len(self.trail) if self.trail else 0
                c = (255, int(180*ratio), int(50*ratio))
                sz = int(ratio * 2) + 1
                pygame.draw.circle(surf, c, (int(p[0]), int(p[1])), sz)
            pygame.draw.circle(surf, self.color, (int(self.x), int(self.y)), 3)
        else:
            for p in self.particles:
                p.draw(surf)


# ==================== 烟花秀管理 ====================
class Show:
    def __init__(self, screen, sw, sh, text_renderer, snd_launch=None, snd_explode=None):
        self.screen = screen
        self.sw = sw
        self.sh = sh
        self.text_renderer = text_renderer
        self.snd_launch = snd_launch
        self.snd_explode = snd_explode
        self.fireworks = []
        self.last_launch = 0
        self.launch_cd = 500
        self.last_text = 0
        self.text_cd = 4500
        self.text_idx = 0
        
        # 遮罩层
        self.fade = pygame.Surface((sw, sh))
        self.fade.fill((0, 0, 0))
        self.fade.set_alpha(25)
    
    def update(self):
        now = pygame.time.get_ticks()
        
        # 普通烟花
        if now - self.last_launch > self.launch_cd:
            x = random.randint(int(self.sw*0.1), int(self.sw*0.9))
            if random.random() < 0.1:
                self.fireworks.append(Firework(x, self.sw, self.sh, self.text_renderer, "heart", 
                    snd_launch=self.snd_launch, snd_explode=self.snd_explode))
            else:
                self.fireworks.append(Firework(x, self.sw, self.sh, self.text_renderer, "normal",
                    snd_launch=self.snd_launch, snd_explode=self.snd_explode))
            self.last_launch = now
            self.launch_cd = random.randint(500, 900)
        
        # 文字烟花
        if now - self.last_text > self.text_cd:
            x = self.sw // 2 + random.randint(-50, 50)
            item = TEXT_LIST[self.text_idx % len(TEXT_LIST)]
            txt, is_friend = item
            self.text_idx += 1
            
            if is_friend:
                # 朋友祝福 - 红红火火的喜庆颜色
                colors = [
                    (255, 50, 50),    # 大红
                    (255, 100, 50),   # 橙红
                    (255, 180, 0),    # 金黄
                    (255, 215, 0),    # 金色
                ]
            else:
                # 其他文字 - 随机颜色
                colors = [
                    (255, 215, 0),    # 金色
                    (255, 150, 180),  # 粉色
                    (100, 220, 255),  # 天蓝
                    (180, 150, 255),  # 淡紫
                    (100, 255, 200),  # 青绿
                    (255, 200, 100),  # 橙黄
                ]
            
            self.fireworks.append(Firework(x, self.sw, self.sh, self.text_renderer, "text", txt, random.choice(colors),
                snd_launch=self.snd_launch, snd_explode=self.snd_explode))
            # 陪衬烟花 - 减少数量
            for _ in range(random.randint(1, 2)):
                sx = random.randint(int(self.sw*0.08), int(self.sw*0.92))
                self.fireworks.append(Firework(sx, self.sw, self.sh, self.text_renderer, "normal",
                    snd_launch=self.snd_launch, snd_explode=self.snd_explode))
            self.last_text = now
            self.text_cd = random.randint(4000, 6000)
        
        self.fireworks = [f for f in self.fireworks if f.update()]
    
    def draw(self):
        self.screen.blit(self.fade, (0, 0))
        for f in self.fireworks:
            f.draw(self.screen)


# ==================== 主程序 ====================
def main():
    # 初始化pygame
    pygame.init()
    pygame.font.init()
    
    # 获取屏幕尺寸
    info = pygame.display.Info()
    sw = info.current_w
    sh = info.current_h
    
    # 创建全屏窗口
    screen = pygame.display.set_mode((sw, sh), pygame.FULLSCREEN)
    pygame.display.set_caption("2026跨年烟花秀")
    pygame.mouse.set_visible(False)
    clock = pygame.time.Clock()
    
    # 初始化文字渲染器
    text_renderer = TextRenderer()
    
    # 初始化音频
    snd_launch = None
    snd_explode = None
    has_sound = False
    
    try:
        pygame.mixer.init()
        pygame.mixer.music.load("mp3/bgm.mp3")
        pygame.mixer.music.set_volume(0.5)
        snd_launch = pygame.mixer.Sound("mp3/launch.mp3")
        snd_explode = pygame.mixer.Sound("mp3/explode.mp3")
        snd_launch.set_volume(0.3)
        snd_explode.set_volume(0.4)
        has_sound = True
        pygame.mixer.music.play(-1)
    except Exception as e:
        print(f"音频加载失败: {e}")
        has_sound = False
    
    # 创建烟花秀
    show = Show(screen, sw, sh, text_renderer, snd_launch, snd_explode)
    
    # 标题字体（使用字体文件）
    title_font = None
    try:
        cn_path = os.path.join("fonts", "china.ttf")
        if os.path.exists(cn_path):
            title_font = pygame.font.Font(cn_path, 52)
        else:
            title_font = pygame.font.SysFont('simhei', 52)
    except:
        title_font = pygame.font.Font(None, 52)
    
    running = True
    start = pygame.time.get_ticks()
    
    try:
        while running:
            for ev in pygame.event.get():
                if ev.type == pygame.QUIT:
                    running = False
                elif ev.type == pygame.KEYDOWN:
                    if ev.key in (pygame.K_ESCAPE, pygame.K_q):
                        running = False
            
            show.update()
            show.draw()
            
            # 开场标题
            elapsed = pygame.time.get_ticks() - start
            if elapsed < 6000:
                alpha = 255 if elapsed < 4500 else int(255 * (6000 - elapsed) / 1500)
                try:
                    t1 = title_font.render("2026 新年快乐", True, (255, 215, 0))
                    t1.set_alpha(alpha)
                    screen.blit(t1, t1.get_rect(center=(sw//2, 50)))
                    t2 = title_font.render("Happy New Year!", True, (255, 182, 193))
                    t2.set_alpha(alpha)
                    screen.blit(t2, t2.get_rect(center=(sw//2, 110)))
                except:
                    pass
            
            pygame.display.flip()
            clock.tick(60)
    
    except Exception as e:
        print(f"运行错误: {e}")
    
    finally:
        # 清理退出
        try:
            if has_sound:
                pygame.mixer.music.stop()
                pygame.mixer.quit()
        except:
            pass
        pygame.quit()


if __name__ == "__main__":
    main()
