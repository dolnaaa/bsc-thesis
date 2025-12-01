# Szakdoga

## Setup

> The development process was done on a NixOS machine, thus NixOS-specific commands are shown below. When running the code outside Nix/NixOS, the packages defined in the `shell.nix` file must be installed globally. Note that `scripts/dev-python.sh` uses a NixOS-specific Docker run attribute to forward the GPU (`--device=nvidia.com/gpu=all`); that GPU forwarding must be configured differently in non-NixOS environments.

In the first terminal:

``` sh
nix-shell shell.nix
./scripts/devnet-up.sh
ip link show veth0   # just to see it exists
```

In the second terminal:

``` sh
# build Python 3.12 image (only when deps change)
docker build -t szakdoga-py:3.12 .

# this runs the docker container and puts you into the shell
./scripts/dev-python.sh
```

## Running the packages

The suggested workflow is to create a tmux session inside the docker container shell to be able to run everything at once.

There is a script that does everything for you by default, that can be run with this command:

```sh
./scripts/tmux-setup.sh veth0 # or your actual interface, like wlo1

# and when you are done, there is no need to kill every process one by one, you can just detach from the tmux session and kill it as one.
# detach with Ctrl + b d
# kill with `tmux kill-session -t szakdoga`
# validate it with `tmux ls`
```

Alternatively, if you want to do it by hand, here is the step by step guide.

```sh
tmux new -s szakdoga
# from this step create panes or windows, the preferred way is to open windows in the session for increased visibility
# Ctrl+b c - creates a window
# Ctrl+b 0-N - switches to the window with the selected index (on the bottom you can see windows with them indexes)
```

Start 4 evaluators (each in its own tmux window or pane):

```bash
python -m evaluator --endpoint tcp://127.0.0.1:7777 --model-type rf   --models-dir ml/models --log-path logs/pred_rf.csv
python -m evaluator --endpoint tcp://127.0.0.1:7777 --model-type lr   --models-dir ml/models --log-path logs/pred_lr.csv
python -m evaluator --endpoint tcp://127.0.0.1:7777 --model-type xgb  --models-dir ml/models --log-path logs/pred_xgb.csv
python -m evaluator --endpoint tcp://127.0.0.1:7777 --model-type lstm --models-dir ml/models --log-path logs/pred_lstm.csv
```

Start dashboard (preferrably also in its own tmux window or pane):

```bash
streamlit run dashboard.py
# this opens the dashboard on http://localhost:8501
```

Start the preprocessing unit:

```bash
# this only publishes the windowed payload to the zmq pipe
python -m preprocessor \
  -i veth0 \
  -f "tcp or udp or icmp" \
  --pub-endpoint tcp://127.0.0.1:7777 \
  --pub-policy window \
  --pub-window 60

# if you want to save the traffic processed data to csv, add these attributes also: `--ts-dir ./out --ts-prefix veth \`
```

When you open the dashboard it should now display each models evaluation result for the past 2 minutes.

### Starting ddos attack against the selected interface

There is a prepared script that creates a mixed normal+ddos traffic on the veth0 interface. so if you start the preprocessing and evaluator modules on the veth0 interface inside docker, and then run the script inside the root machine's nix shell as sudo, you will get ddos traffic on veth0.

So in the docker container:

```sh
./scripts/tmux-setup.sh veth0
```

And then when you want to simulate various ddos attacks in there run the next command in the root machine's nix shell:

```sh
sudo bash ./scripts/mixed_ddos_scenario_big.sh --target 10.0.0.2 --iface veth0
```

## Development setup

First and the most important thing if you want to use this preprocessing unit to create better and reproducible datasets, is to record your network traffic with tcpdump or wireshark or simmilar into a pcap file, then when starting the processing unit, replay the pcap file onto the selected interface and writing it to a csv.
You can skip the pcap creation part but then the exact same scenario wont be reusable later.

In case you created separate normal traffic and ddos traffic csv files, you can plug them all into the `ml/build_labeled_dataset.ipynb` notebook and it will create a labeled concatenated csv file.

The best would be to create a singular huge csv file that represents a correct network traffic of a certain time slice, which has normal and ddos traffic both. The labeling of that kind of csv file is a manual task, a notebook can be written for that also.

When the csv file is ready, it can be plugged into the `ml/*_baseline.ipynb` notebook and then it can be run. That process, for all models will train, evaluate and save the respective model as a set of joblib/keras files into `ml/models`.

After this the already described evaluator setup can be executed.

## Optional mirroring to the veth0 interface from real one like wlo1

Optionally you can mirror real traffic from one of your host interfaces into the veth test link. This lets you feed realistic wlo1 (or similar) traffic into the preprocessing unit while still keeping everything local.

If you also want to mirror traffic from a real interface, pass the extra parameter:

```sh
./scripts/devnet-up.sh --mirror wlo1
```

This still creates the same veth0 <-> ns1:veth1 test link, and additionally installs iptables rules that duplicate packets going in and out of wlo1 and route the copies into the veth link. The mirrored packets travel over veth0, so the preprocessor module and the ddos scripts can see both the synthetic and the real traffic on that interface.

When you are finished, you can tear the setup down the usual way:

```sh
./scripts/devnet-down.sh
```

This removes the veth+netns link and also cleans up the extra mirroring rules if they were enabled.

## OLD - Local test network

You can spin up a veth+netns test link and generate traffic locally.

```sh
# 1) Enter dev shell
nix-shell shell.nix

# 2) Create test link: host veth0 <-> ns1:veth1
./scripts/devnet-up.sh
ip link show veth0 # confirmation

# 3) Run the preprocessor on the host end
sudo python3 -m preprocessor -i veth0 -f "tcp or udp or icmp"
# (add '--ts-dir ./out --ts-prefix veth' if you want CSVs)
sudo python3 -m preprocessor -i veth0 -f "tcp or udp or icmp" --ts-dir ./out --ts-prefix veth

# 4) In another terminal, send some traffic from the namespace
./scripts/traffic-ns.sh ping    # ICMP
./scripts/traffic-ns.sh tcp     # TCP SYN trickle
./scripts/traffic-ns.sh udp     # UDP bursts

# optional: replay a pcap
./scripts/replay-pcap.sh veth0 ./pcaps/test.pcap

# 5) Tear down when done
./scripts/devnet-down.sh
ip link show veth0 # confirmation
```
