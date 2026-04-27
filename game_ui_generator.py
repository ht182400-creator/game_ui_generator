# -*- coding: utf-8 -*-
"""
游戏界面 AI 生成工具
基于 Stable Diffusion / FLUX.1 文生图

使用方法:
    1. 阿里天池实验室: https://tianchi.aliyun.com/
    2. Kaggle: https://www.kaggle.com
    3. 本地: pip install diffusers transformers accelerate

依赖安装:
    pip install diffusers transformers accelerate pillow
    
运行:
    python game_ui_generator.py
"""

import os
from datetime import datetime

# ===================== 可配置参数 =====================
MODEL_NAME = "stabilityai/stable-diffusion-3-medium"  # SD3 模型
# MODEL_NAME = "black-forest-labs/FLUX.1-dev"         # 备选: FLUX.1

OUTPUT_DIR = "./game_assets"  # 输出目录

# ===================== 平台检测 =====================
IS_COLAB = False
IS_KAGGLE = False

try:
    import google.colab
    IS_COLAB = True
except ImportError:
    pass

if os.path.exists("/kaggle") or os.path.exists("/root/.kaggle"):
    IS_KAGGLE = True

if IS_COLAB:
    print("[INFO] 检测到 Google Colab 环境")
elif IS_KAGGLE:
    print("[INFO] 检测到 Kaggle 环境")
else:
    print("[INFO] 检测到本地环境")
# ===================== ===================== =====================

# 生成参数
DEFAULT_STEPS = 30        # 推理步数 (越多越精细, 但更慢)
DEFAULT_WIDTH = 1024      # 输出宽度
DEFAULT_HEIGHT = 1024     # 输出高度
DEFAULT_SEED = None       # 随机种子, 设为 None 则每次不同
# ===================== ===================== =====================


def setup_pipeline():
    """初始化模型 pipeline"""
    from diffusers import StableDiffusion3Pipeline
    import torch
    
    print(f"[INFO] 加载模型: {MODEL_NAME}")
    print("[INFO] 首次运行会下载模型, 请耐心等待...")
    
    # 使用 float16 加速, 节省显存
    pipe = StableDiffusion3Pipeline.from_pretrained(
        MODEL_NAME,
        torch_dtype=torch.float16,
    )
    
    # 如果有 GPU 就用 GPU, 否则用 CPU (很慢)
    if torch.cuda.is_available():
        pipe = pipe.to("cuda")
        print("[INFO] 使用 GPU 加速")
    else:
        print("[WARNING] 未检测到 GPU, 将使用 CPU 运行 (会很慢)")
    
    return pipe


def generate_image(pipe, prompt, negative_prompt="", width=1024, height=1024, steps=30, seed=None):
    """生成单张图片"""
    import torch
    from diffusers import EulerAncestralDiscreteScheduler
    
    # 设置调度器
    pipe.scheduler = EulerAncestralDiscreteScheduler.from_config(
        pipe.scheduler.config
    )
    
    # 设置种子
    generator = None
    if seed is not None:
        generator = torch.Generator(device=pipe.device).manual_seed(seed)
    
    print(f"[INFO] 生成中: {prompt[:50]}...")
    
    # 核心生成
    image = pipe.generate(
        prompt=prompt,
        negative_prompt=negative_prompt,
        width=width,
        height=height,
        num_inference_steps=steps,
        generator=generator,
    ).images[0]
    
    return image


def save_image(image, filename, auto_download=False):
    """保存图片到文件
    
    Args:
        image: PIL Image 对象
        filename: 文件名
        auto_download: 是否在云平台自动下载
    """
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    filepath = os.path.join(OUTPUT_DIR, filename)
    image.save(filepath)
    print(f"[保存] {filepath}")
    
    # 云平台自动下载
    if auto_download and (IS_COLAB or IS_KAGGLE):
        try:
            if IS_COLAB:
                from google.colab import files
                print(f"[下载] 正在触发浏览器下载: {filename}")
                files.download(filepath)
            elif IS_KAGGLE:
                # Kaggle 不支持 programmatic download，需要手动下载
                print(f"[提示] Kaggle 用户请右键点击文件 -> Download 进行下载")
        except Exception as e:
            print(f"[下载] 下载失败: {e}")
    
    return filepath


# ===================== 游戏界面提示词库 =====================

# 通用负面提示词
COMMON_NEGATIVE = """
ugly, blurry, low quality, distorted, deformed, bad anatomy, 
missing fingers, extra limbs, poorly drawn face, mutated, 
watermark, signature, text, logo, UI wireframe, mockup
"""

# --------------------- 角色立绘 ---------------------
CHARACTER_PROMPTS = {
    "战士": {
        "prompt": """
        game character portrait, male warrior, heavy armor, 
        sword and shield, battle-worn, determined expression, 
        fantasy RPG style, detailed, 4K, cinematic lighting, 
        dark background, central composition
        """,
    },
    "法师": {
        "prompt": """
        game character portrait, female mage, flowing robes, 
        magical staff, arcane symbols, glowing eyes, 
        ethereal atmosphere, fantasy RPG style, detailed, 4K, 
        mystical lighting, dark background
        """,
    },
    "刺客": {
        "prompt": """
        game character portrait, ninja assassin, dark cloak, 
        dual daggers, stealth stance, mysterious, shadows, 
        cyberpunk fantasy, detailed, 4K, dramatic lighting
        """,
    },
    "弓手": {
        "prompt": """
        game character portrait, elf archer, elegant bow, 
        green tunic, pointed ears, forest theme, 
        concentration expression, fantasy RPG, detailed, 4K
        """,
    },
}

# --------------------- 游戏 UI 界面 ---------------------
UI_PROMPTS = {
    "主菜单": {
        "prompt": """
        game main menu UI, dark fantasy theme, golden ornate frame, 
        medieval style buttons, mystical background, 
        rusted metal decorations, parchment texture, 
        cohesive game interface design, high quality, 4K
        """,
    },
    "血条/生命值": {
        "prompt": """
        game health bar UI, red gradient fill, ornate frame, 
        medieval gold trim, blood drop icon, 
        RPG interface element, smooth design, 4K, transparent
        """,
    },
    "技能图标": {
        "prompt": """
        game skill icon set, 8 magical abilities, circular icons, 
        fire ice lightning healing buffs, fantasy style, 
        glowing effects, cohesive design, 4K, transparent
        """,
    },
    "背包格子": {
        "prompt": """
        game inventory slot grid, brown leather frame, 
        metal corners, empty slots, RPG item grid, 
        dark fantasy style, detailed texture, 4K
        """,
    },
    "对话框": {
        "prompt": """
        game dialogue box, NPC conversation UI, 
        ornate golden frame, parchment background, 
        name plate area, choice buttons, RPG style, 4K
        """,
    },
    "地图图标": {
        "prompt": """
        game minimap icons, location markers, town dungeon 
        boss player icons, fantasy style, cohesive set, 4K
        """,
    },
}

# --------------------- 场景概念图 ---------------------
SCENE_PROMPTS = {
    "主城": {
        "prompt": """
        game scene, fantasy medieval town, busy marketplace, 
        stone buildings, warm lighting, NPCs walking, 
        detailed environment, concept art, 4K
        """,
    },
    "地下城": {
        "prompt": """
        game scene, dark dungeon, torch lighting, 
        stone walls, treasure chest, mysterious atmosphere, 
        fog effects, detailed, concept art, 4K
        """,
    },
    "森林": {
        "prompt": """
        game scene, enchanted forest, magical glow, 
        giant trees, fireflies, mystical atmosphere, 
        fantasy art style, detailed, concept art, 4K
        """,
    },
    "城堡": {
        "prompt": """
        game scene, dark castle exterior, stormy sky, 
        lightning, gothic architecture, looming, 
        dramatic atmosphere, concept art, 4K
        """,
    },
}

# --------------------- 道具图标 ---------------------
ITEM_PROMPTS = {
    "武器": {
        "prompt": """
        game item icon, legendary sword, glowing runes, 
        golden hilt, fire effects, floating, transparent BG, 
        RPG loot, detailed, 4K
        """,
    },
    "药水": {
        "prompt": """
        game item icon, health potion, red liquid, 
        glass flask, cork stopper, glowing, 
        transparent background, RPG item, 4K
        """,
    },
    "宝石": {
        "prompt": """
        game item icon, magical gems set, ruby emerald sapphire 
        amethyst, glowing crystals, transparent background, 
        RPG treasure, detailed, 4K
        """,
    },
    "装备": {
        "prompt": """
        game item icon, chest armor, legendary tier, 
        gold trim, glowing enchantment, floating, 
        transparent background, RPG loot, 4K
        """,
    },
}

# --------------------- 2D 像素风格 ---------------------
PIXEL_PROMPTS = {
    "像素角色": {
        "prompt": """
        pixel art game character, 16-bit style RPG hero, 
        knight class, walking animation sprite, 
        retro game aesthetic, vibrant colors
        """,
    },
    "像素道具": {
        "prompt": """
        pixel art items, health potion sword shield key, 
        16-bit style, game icons, transparent background, 
        retro RPG aesthetic
        """,
    },
    "像素场景": {
        "prompt": """
        pixel art background, side-scrolling game level, 
        forest theme, parallax layers, 16-bit style, 
        retro game aesthetic
        """,
    },
}


def generate_character(pipe, character_type="战士", **kwargs):
    """生成角色立绘"""
    if character_type not in CHARACTER_PROMPTS:
        print(f"[错误] 未知角色类型: {character_type}")
        print(f"可用类型: {list(CHARACTER_PROMPTS.keys())}")
        return None
    
    prompt_data = CHARACTER_PROMPTS[character_type]
    image = generate_image(
        pipe, 
        prompt_data["prompt"], 
        negative_prompt=COMMON_NEGATIVE,
        **kwargs
    )
    
    timestamp = datetime.now().strftime("%H%M%S")
    filename = f"character_{character_type}_{timestamp}.png"
    return save_image(image, filename)


def generate_ui(pipe, ui_type="主菜单", **kwargs):
    """生成游戏 UI"""
    if ui_type not in UI_PROMPTS:
        print(f"[错误] 未知 UI 类型: {ui_type}")
        print(f"可用类型: {list(UI_PROMPTS.keys())}")
        return None
    
    prompt_data = UI_PROMPTS[ui_type]
    image = generate_image(
        pipe,
        prompt_data["prompt"],
        negative_prompt=COMMON_NEGATIVE,
        **kwargs
    )
    
    timestamp = datetime.now().strftime("%H%M%S")
    filename = f"ui_{ui_type}_{timestamp}.png"
    return save_image(image, filename)


def generate_scene(pipe, scene_type="主城", **kwargs):
    """生成场景概念图"""
    if scene_type not in SCENE_PROMPTS:
        print(f"[错误] 未知场景类型: {scene_type}")
        print(f"可用类型: {list(SCENE_PROMPTS.keys())}")
        return None
    
    prompt_data = SCENE_PROMPTS[scene_type]
    image = generate_image(
        pipe,
        prompt_data["prompt"],
        negative_prompt=COMMON_NEGATIVE,
        **kwargs
    )
    
    timestamp = datetime.now().strftime("%H%M%S")
    filename = f"scene_{scene_type}_{timestamp}.png"
    return save_image(image, filename)


def generate_item(pipe, item_type="武器", **kwargs):
    """生成道具图标"""
    if item_type not in ITEM_PROMPTS:
        print(f"[错误] 未知道具类型: {item_type}")
        print(f"可用类型: {list(ITEM_PROMPTS.keys())}")
        return None
    
    prompt_data = ITEM_PROMPTS[item_type]
    image = generate_image(
        pipe,
        prompt_data["prompt"],
        negative_prompt=COMMON_NEGATIVE,
        **kwargs
    )
    
    timestamp = datetime.now().strftime("%H%M%S")
    filename = f"item_{item_type}_{timestamp}.png"
    return save_image(image, filename)


def generate_pixel_art(pipe, pixel_type="像素角色", **kwargs):
    """生成像素风格素材"""
    if pixel_type not in PIXEL_PROMPTS:
        print(f"[错误] 未知像素类型: {pixel_type}")
        print(f"可用类型: {list(PIXEL_PROMPTS.keys())}")
        return None
    
    prompt_data = PIXEL_PROMPTS[pixel_type]
    image = generate_image(
        pipe,
        prompt_data["prompt"],
        negative_prompt=COMMON_NEGATIVE,
        **kwargs
    )
    
    timestamp = datetime.now().strftime("%H%M%S")
    filename = f"pixel_{pixel_type}_{timestamp}.png"
    return save_image(image, filename)


def custom_generate(pipe, prompt, filename=None, **kwargs):
    """自定义生成 - 输入你自己的提示词"""
    image = generate_image(
        pipe,
        prompt,
        negative_prompt=COMMON_NEGATIVE,
        **kwargs
    )
    
    if filename is None:
        timestamp = datetime.now().strftime("%H%M%S")
        filename = f"custom_{timestamp}.png"
    
    return save_image(image, filename)


def batch_generate_characters(pipe, **kwargs):
    """批量生成所有角色类型"""
    print("\n" + "="*50)
    print("批量生成角色立绘")
    print("="*50)
    
    results = []
    for char_type in CHARACTER_PROMPTS.keys():
        try:
            filepath = generate_character(pipe, char_type, **kwargs)
            results.append((char_type, filepath))
        except Exception as e:
            print(f"[错误] 生成 {char_type} 失败: {e}")
    
    return results


def batch_generate_ui(pipe, **kwargs):
    """批量生成所有 UI 类型"""
    print("\n" + "="*50)
    print("批量生成游戏 UI")
    print("="*50)
    
    results = []
    for ui_type in UI_PROMPTS.keys():
        try:
            filepath = generate_ui(pipe, ui_type, **kwargs)
            results.append((ui_type, filepath))
        except Exception as e:
            print(f"[错误] 生成 {ui_type} 失败: {e}")
    
    return results


def print_menu():
    """打印菜单"""
    print("\n" + "="*50)
    print("🎮 游戏界面 AI 生成工具")
    print("="*50)
    print("\n可用功能:")
    print("  1. 生成角色立绘")
    print("  2. 生成游戏 UI")
    print("  3. 生成场景概念图")
    print("  4. 生成道具图标")
    print("  5. 生成像素风格素材")
    print("  6. 自定义提示词生成")
    print("  7. 批量生成 (角色立绘)")
    print("  8. 批量生成 (游戏 UI)")
    print("\n  0. 退出")
    print("="*50)


def main():
    """主函数"""
    print("[INFO] 初始化中...")
    
    try:
        pipe = setup_pipeline()
    except Exception as e:
        print(f"[错误] 模型加载失败: {e}")
        print("\n[解决方案]")
        print("1. 确保网络连接正常 (需要下载模型)")
        print("2. 或手动下载模型到本地:")
        print("   huggingface-cli download stabilityai/stable-diffusion-3-medium")
        return
    
    print("\n✅ 模型加载完成!")
    print_menu()
    
    while True:
        try:
            choice = input("\n请选择功能 (0-8): ").strip()
            
            if choice == "0":
                print("再见!")
                break
            
            elif choice == "1":
                print(f"\n可用角色: {list(CHARACTER_PROMPTS.keys())}")
                char_type = input("选择角色类型: ").strip()
                generate_character(pipe, char_type)
            
            elif choice == "2":
                print(f"\n可用 UI: {list(UI_PROMPTS.keys())}")
                ui_type = input("选择 UI 类型: ").strip()
                generate_ui(pipe, ui_type)
            
            elif choice == "3":
                print(f"\n可用场景: {list(SCENE_PROMPTS.keys())}")
                scene_type = input("选择场景类型: ").strip()
                generate_scene(pipe, scene_type)
            
            elif choice == "4":
                print(f"\n可用道具: {list(ITEM_PROMPTS.keys())}")
                item_type = input("选择道具类型: ").strip()
                generate_item(pipe, item_type)
            
            elif choice == "5":
                print(f"\n可用像素: {list(PIXEL_PROMPTS.keys())}")
                pixel_type = input("选择像素类型: ").strip()
                generate_pixel_art(pipe, pixel_type)
            
            elif choice == "6":
                prompt = input("\n输入你的提示词: ").strip()
                if prompt:
                    filename = input("输出文件名 (留空自动生成): ").strip()
                    custom_generate(pipe, prompt, filename or None)
            
            elif choice == "7":
                batch_generate_characters(pipe)
            
            elif choice == "8":
                batch_generate_ui(pipe)
            
            else:
                print("无效选择，请重试!")
                print_menu()
        
        except KeyboardInterrupt:
            print("\n\n已退出")
            break
        except Exception as e:
            print(f"[错误] {e}")


if __name__ == "__main__":
    main()


# ===================== 便捷云平台下载函数 =====================

def download_all():
    """下载所有生成的文件（打包成 zip）"""
    import shutil
    from google.colab import files
    
    if not (IS_COLAB or IS_KAGGLE):
        print("[INFO] 本地环境无需下载，文件已保存在 game_assets 目录")
        return
    
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    
    # 列出所有文件
    files_list = []
    for root, dirs, files in os.walk(OUTPUT_DIR):
        for f in files:
            if f.endswith(('.png', '.jpg', '.jpeg', '.zip')):
                files_list.append(os.path.join(root, f))
    
    if not files_list:
        print("[提示] 没有找到任何生成的文件")
        return
    
    print(f"[INFO] 找到 {len(files_list)} 个文件:")
    for f in files_list:
        print(f"  - {f}")
    
    # 打包
    zip_path = "./game_assets_all.zip"
    if os.path.exists(OUTPUT_DIR):
        shutil.make_archive("game_assets_all", 'zip', OUTPUT_DIR)
        print(f"[INFO] 已打包为 {zip_path}")
    
    # Colab 下载
    if IS_COLAB:
        print("[下载] 正在下载...")
        files.download(zip_path)
    else:
        print("[提示] 请手动下载 zip 文件")


def list_generated_files():
    """列出所有已生成的文件"""
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    
    print(f"\n📁 输出目录: {os.path.abspath(OUTPUT_DIR)}")
    print("="*50)
    
    files_list = []
    for root, dirs, files in os.walk(OUTPUT_DIR):
        for f in files:
            if f.endswith(('.png', '.jpg', '.jpeg')):
                filepath = os.path.join(root, f)
                size = os.path.getsize(filepath) / 1024  # KB
                files_list.append((filepath, size))
    
    if not files_list:
        print("[提示] 还没有生成任何文件")
    else:
        print(f"[INFO] 共 {len(files_list)} 个文件:\n")
        for filepath, size in sorted(files_list):
            print(f"  📄 {os.path.basename(filepath)} ({size:.1f} KB)")
    
    return files_list
