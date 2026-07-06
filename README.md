# arch-mage

Terminal AI assistant for Arch Linux. Uses a local Ollama model.
Accepts stdin, streams responses, and can copy extracted commands
to the Wayland clipboard.

## Requirements

- ollama (with a model pulled, e.g. llama3.2:3b)
- python 3.8+
- wl-copy (for --copy flag on Wayland) or xclip (for X11)

## Installation

Clone this repository:

    git clone https://github.com/yourusername/arch-mage.git
    cd arch-mage

Make the script executable:

    chmod +x mage.py

Add an alias to your .bashrc or .zshrc:

    alias mage="python3 /path/to/arch-mage/mage.py"

Source your shell configuration:

    source ~/.bashrc

## Usage

Basic query:

    mage "how to list all installed packages by size"

Pipe input from another command:

    dmesg | mage

Extract and copy the shell command from the response:

    mage -c "show me the pacman command to remove orphans"

Use a different model:

    mage -m llama3.2:3b "what is my kernel version"

Raw output (no formatting, good for piping):

    mage -r "list all usb devices" > output.txt

## Configuration

First run creates ~/.config/arch-mage/config.json
Edit it to change default model, temperature, or system prompt.

## License

MIT
