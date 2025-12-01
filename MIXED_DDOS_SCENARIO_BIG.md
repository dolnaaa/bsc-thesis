### How to use

Generate one scenario:

```bash
./scripts/devnet-up.sh --mirror wlo1

python -m preprocessor \
  -i veth0 \
  -f "tcp or udp or icmp" \
  --ts-dir ./out \
  --ts-prefix scenario1 \
  --pub-endpoint tcp://127.0.0.1:7777 \
  --pub-policy window \
  --pub-window 60
```

In another terminal:

```bash
sudo bash ./scripts/mixed_ddos_scenario_big.sh --log logs/attacks_scenario1.csv --target 10.0.0.2 --iface veth0
```

When finished, stop the preprocessor, then label with the labeling notebook in `ml/build_labeled_dataset_from_scenario.ipynb`.