import argparse
from apps.narwhal.data import compact
p=argparse.ArgumentParser(description='Strip internal validation provenance; retain visualization fields.')
p.add_argument('source'); p.add_argument('destination'); a=p.parse_args(); compact(a.source,a.destination)
