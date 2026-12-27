# -*- coding: utf-8 -*-
# @Function: 数据目录重定向 / Data directory redirection
# 仅供测试在运行时将存档目录指向临时目录，避免测试重置玩家真实存档。
# 生产代码请勿调用；config.DATA_DIR / DATA_FILE 保持纯常量路径，
# 使静态安全扫描能正确判定 data_manager 的写入目标。

import os
import sys

import src.config as _config


def redirect_data_dir(target_dir: str) -> None:
    """将数据目录重定向到 target_dir / Redirect save directory (test isolation only)"""
    os.makedirs(target_dir, exist_ok=True)
    new_file = os.path.join(target_dir, "game_data.json")
    _config.DATA_DIR = target_dir
    _config.DATA_FILE = new_file

    # data_manager 在 import 时绑定了 DATA_FILE 常量；同步模块全局与单例，
    # 确保任何导入顺序下重定向都立即生效。
    dm_module = sys.modules.get("src.models.data_manager")
    if dm_module is not None:
        dm_module.DATA_FILE = new_file
        dm_cls = getattr(dm_module, "DataManager", None)
        if dm_cls is not None:
            dm_cls._instance = None
