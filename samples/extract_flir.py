"""Optional, offline conversion of the two bundled study examples only."""
from pathlib import Path
import numpy as np
import flyr

HERE = Path(__file__).resolve().parent


def main():
    for name, x, y, shown in [('healthy', 114, 54, 38.0), ('corroded', 113, 50, 38.6)]:
        src = HERE.parent / 'ml' / 'examples' / (name + '.jpg')
        thermo = flyr.unpack(str(src))
        grid = thermo.celsius
        if grid.shape != (120, 160) or not np.isfinite(grid).all():
            raise ValueError('Unexpected sensor output')
        if abs(grid[y, x] - shown) > 0.25:
            raise ValueError('Spot reading differs from the expected camera readout')
        out = HERE / f'flir_{name}.csv'
        np.savetxt(out, grid, fmt='%.4f', delimiter=',')
        print(out.name, thermo.metadata)
        print('Peak', grid.max(), 'Spot', grid[y, x], 'Display', shown)


if __name__ == '__main__':
    main()
