# Registra o llama-swap (llama.cpp Vulkan) como tarefa de logon na porta 11434
# e desativa o Ollama. Ver docs/minipc-ryzen6800h-vulkan.md, seção "Servidor permanente".
#
# Pré-requisitos: C:\LLM\llama.cpp (build win-vulkan-x64), C:\LLM\llama-swap\llama-swap.exe,
# GGUFs em C:\LLM\models e o config em C:\LLM\llama-swap\config.yaml (cópia: llm/llama-swap.yaml).
#
# Rodar como usuário comum. A regra de firewall (último bloco) precisa de PowerShell como Administrador.

$exe = 'C:\LLM\llama-swap\llama-swap.exe'
$cfg = 'C:\LLM\llama-swap\config.yaml'

# 1. Desativar o Ollama (tarefa e atalho de inicialização), sem desinstalar
Disable-ScheduledTask -TaskName OllamaServe -ErrorAction SilentlyContinue | Out-Null
Get-Process ollama*, 'ollama app' -ErrorAction SilentlyContinue | Stop-Process -Force
$lnk = "$env:APPDATA\Microsoft\Windows\Start Menu\Programs\Startup\Ollama.lnk"
if (Test-Path $lnk) { Move-Item $lnk C:\LLM\dl\Ollama.lnk.disabled -Force }

# 2. Tarefa de logon do llama-swap
$a = New-ScheduledTaskAction -Execute $exe -Argument "-config $cfg -listen 0.0.0.0:11434" -WorkingDirectory (Split-Path $exe)
$t = New-ScheduledTaskTrigger -AtLogOn -User $env:USERNAME
$s = New-ScheduledTaskSettingsSet -ExecutionTimeLimit 0 -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 1) -AllowStartIfOnBatteries
Register-ScheduledTask -TaskName LlamaSwap -Action $a -Trigger $t -Settings $s -Force | Out-Null
Start-ScheduledTask -TaskName LlamaSwap

# 3. (Administrador) liberar a porta só para a tailnet (100.64.0.0/10)
# New-NetFirewallRule -DisplayName 'llama-swap (tailnet)' -Direction Inbound -Action Allow `
#   -Program $exe -Protocol TCP -LocalPort 11434 -RemoteAddress 100.64.0.0/10
