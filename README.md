# 用 chezmoi 管理 dotfiles

`.chezmoiroot` 指定 `home/` 为部署清单。模板从 `.chezmoi.sourceDir` 的上一级找到仓库原件，创建绝对软链。仓库必须长期保留在固定位置。不要把真实 HOME 指向临时工作树。

| 目标 | 仓库原件 | 范围 |
| --- | --- | --- |
| `~/.gitconfig` | `git/gitconfig` | 通用 |
| `~/.zshrc` | `oh-my-zsh/zshrc` | 通用 |
| `~/.vimrc` | `vim/vimrc` | 通用 |
| `~/.config/nvim` | `nvim/` 整个目录 | 通用 |
| `~/.config/i3/config` | `i3/config` | Linux |
| `~/.config/polybar` | `polybar/` 整个目录 | Linux |
| `~/.local/share/fonts/BarPixel.ttf` | `polybar/BarPixel.ttf` | Linux |
| `~/.config/rofi/config.rasi` | `rofi/config.rasi` | Linux |

chezmoi 还管理所需父目录。Ranger 及其 `ranger_devicons` 子模块、skhd、yabai 和仓库辅助文件均不自动部署。使用 Ranger 时可在仓库单独运行 `git submodule update --init -- ranger/plugins/ranger_devicons`。Vim 保留了原有 `source ./…` 写法，依赖启动时的工作目录，软链不会改变它。可从仓库的 `vim/` 目录启动 Vim。

## 安装与检查

安装 Git 和 [chezmoi](https://www.chezmoi.io/install/)（macOS 可用 `brew install chezmoi`）。用 `git clone <仓库地址> "$HOME/.local/share/chezmoi"` 克隆含本次迁移的版本。已有稳定副本时将下面的 `src` 改为其绝对路径。先确认原件适合本机，尤其是 Git 身份和 shell 初始化配置。

```bash
src="$HOME/.local/share/chezmoi"
chezmoi -S "$src" managed
chezmoi -S "$src" status
```

只在本机查看差异。保留个人身份、令牌等敏感差异在仓库外。若某个文件需要保留为本地独立配置，先解决冲突再启用，切勿用强制覆盖跳过检查。

## 从旧链接或普通文件切换

以下步骤使用同一 Bash 会话，关闭可能写入配置的应用。检查 `.config` 及 Linux 上的 `i3`、`rofi` 父目录，遇到软链或非目录先停下核实。确认目标与备份目录在同一文件系统。检查 `nvim` 整目录中有无独有文件。若旧链接指向即将改动的仓库，另行备份它指向的原件，保留旧仓库直到回退期结束。

```bash
targets=(.gitconfig .zshrc .vimrc .config/nvim)
if [[ $(uname -s) == Linux ]]; then
  targets+=(.config/i3/config .config/rofi/config.rasi)
  targets+=(.config/polybar .local/share/fonts/BarPixel.ttf)
fi
backup=$(mktemp -d "$HOME/.dotfiles-backup.XXXXXXXX") || exit 1
printf 'Backup %s\n' "$backup"
(
  set -eu
  for t in "${targets[@]}"; do
    p="$HOME/$t"
    if [[ -L "$p" || -e "$p" ]]; then
      mkdir -p "$(dirname "$backup/$t")"
      mv "$p" "$backup/$t"
    fi
  done
)
```

记录备份路径。`mv` 不带尾部斜杠，移动链接本身，包括断链。若中途失败，只还原已经移走的项，停止部署。确认所有目标空出后预览，核对范围再执行。

```bash
chezmoi -S "$src" apply --dry-run --verbose
chezmoi -S "$src" apply
chezmoi -S "$src" status
```

## Ubuntu 上的 i3 悬浮控件与 XRDP

使用 X11 和 i3 ≥ 4.22。部署前检查已有的 `~/.config/polybar` 整个目录和 `~/.local/share/fonts` 路径，按上文备份。安装依赖并在 `chezmoi apply` 后刷新字体、检查配置。

```bash
sudo apt install i3-wm polybar python3 python3-configobj variety x11-utils x11-xserver-utils fontconfig fonts-noto-cjk fonts-jetbrains-mono util-linux feh rofi dex network-manager-gnome
fc-cache -f ~/.local/share/fonts
fc-match 'Bar Pixel'
polybar -v  # 检查 +i3
i3 -C -c ~/.config/i3/config
```

另装 Symbols Nerd Font Mono。Linux 部署还会写入 `~/.local/bin` 下的启动脚本和 `~/.local/share/applications` 下的桌面入口，请先核对同名文件并单独备份。XRDP 使用 Xsession 时，首次创建的 `~/.xsession` 关闭屏保和 DPMS 并启动 i3。已有启动文件和缩放设置会保留。默认 2 倍，使用 Rofi 中的 App Scale 或 `~/.local/bin/app-scale set 1` 切换。Chrome 可能需要手动退出再打开。

登录后左下角控制 Variety 上一张、暂停和下一张，右下角切换工作区。五张仓库图片链接到 `~/Pictures/Wallpapers`，保留已占用的路径。`i3-variety` 仅在首次启动时载入 `~/.local/share/i3-variety.json`，其中启用了在线来源。用 `~/.local/bin/i3-variety --export` 查看可迁移偏好，审查后更新仓库中的 JSON。导出统一用 `~/Pictures/文件名` 标识五张图片，恢复时映射到上述子目录。若要主动更新已有配置，先退出 Variety 并备份其配置，再运行 `~/.local/bin/i3-variety --restore`。

仓库自带 Bar Pixel，ASCII 来自 X.Org [font-misc-misc 1.1.3](https://www.x.org/releases/individual/font/font-misc-misc-1.1.3.tar.xz) 中公共领域的 `5x8.bdf`，图标由 `polybar/font.py` 绘制。需要重建时，在安装了 `fonttools` 的 Python 环境执行 `python3 polybar/font.py /path/to/5x8.bdf`。中文回退到 Noto Sans CJK SC。

## 回退

Linux 上先退出 i3 会话，在其他终端按下文恢复备份，执行 `fc-cache -f` 后重新登录。若原配置使用 i3status，请确保已安装 `i3status`。旧链接如果指向本仓库，需要同时恢复先前备份的 i3 配置原件。

使用切换时的 `backup` 和 `targets`。逐项确认当前目标是这次创建的软链或仍缺失，遇到其他内容先另存并人工核对。以下操作把新链接留在备份目录，恢复原文件、目录及链接。原来缺失的目标保持缺失。若新建了父目录，只在确认原先不存在且仍为空时用 `rmdir` 清理。

```bash
(
  set -eu
  test -d "${backup:?}"
  mkdir "$backup/new"
  for t in "${targets[@]}"; do
    p="$HOME/$t"
    if [[ -L "$p" ]]; then
      mkdir -p "$(dirname "$backup/new/$t")"
      mv "$p" "$backup/new/$t"
    elif [[ -e "$p" ]]; then
      exit 1
    fi
    if [[ -L "$backup/$t" || -e "$backup/$t" ]]; then
      mv "$backup/$t" "$p"
    fi
  done
)
```

## 日常编辑与同步

直接编辑仓库原件。通过软链写入也会改动仓库，包括 `git config --global` 和应用自动生成的 Neovim 文件。用 `git -C "$src" status` 和本地 Git diff 审核，只提交需要共享的内容。同步前保存本地修改，再用 `git -C "$src" pull --ff-only` 更新。原件变化立即可见，应用可能需要重载。映射变化时重新检查 `managed`、`status` 和预览后再 `apply`。移动仓库前先备份旧链接，使用新路径重新部署。
