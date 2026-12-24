# 用 chezmoi 管理 dotfiles

`.chezmoiroot` 指定 `home/` 为部署清单。模板从 `.chezmoi.sourceDir` 的上一级找到仓库原件，创建绝对软链。仓库必须长期保留在固定位置。不要把真实 HOME 指向临时工作树。

| 目标 | 仓库原件 | 范围 |
| --- | --- | --- |
| `~/.gitconfig` | `git/gitconfig` | 通用 |
| `~/.zshrc` | `oh-my-zsh/zshrc` | 通用 |
| `~/.vimrc` | `vim/vimrc` | 通用 |
| `~/.config/nvim` | `nvim/` 整个目录 | 通用 |
| `~/.config/i3/config` | `i3/config` | Linux |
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

## 回退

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
