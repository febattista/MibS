"""Write the solved instances again with their rows and columns in five random orders.
The order changes only the path of the solver, so the spread between orders shows how
much of a difference between two settings is luck.

    python permute.py

reads ID_DATA and writes ID_ORDERS/TESTSET-p1, ..., ID_ORDERS/TESTSET-p5 (see README.md).
The orders depend only on the instance's name and on the number of the order, so every
machine gets the same files."""

import os
import random

from idCommon import IBLP, INTERDICTION, ORDERS, listFile, ordersDir, path


def readList(name):
    with open(name) as f:
        return [line.strip() for line in f if line.strip() and not line.startswith('#')]


class Mps:
    """An MPS file whose rows and columns can be written in another order. All numbers
    are kept as text."""

    def __init__(self, name):
        self.objective = None
        self.name = ''
        self.rows = []          # (type, name), without the objective
        self.columns = []       # (name, whether integer, [(row name, value), ...])
        self.rest = []          # the lines of the other sections
        section = None
        isInteger = False
        with open(name) as f:
            for line in f:
                if line[0] == '*' or not line.strip():
                    continue
                t = line.split()
                if not line[0].isspace():
                    section = t[0]
                    if section == 'NAME':
                        self.name = ' '.join(t[1:])
                    elif section not in ('ROWS', 'COLUMNS'):
                        self.rest.append(line)
                elif section == 'ROWS':
                    if t[0] == 'N':
                        if self.objective is not None:
                            raise ValueError('%s: more than one N row' % name)
                        self.objective = t[1]
                    else:
                        self.rows.append((t[0], t[1]))
                elif section == 'COLUMNS':
                    if t[1] == "'MARKER'":
                        isInteger = t[2] == "'INTORG'"
                        continue
                    if not self.columns or self.columns[-1][0] != t[0]:
                        self.columns.append((t[0], isInteger, []))
                    self.columns[-1][2].extend(zip(t[1::2], t[2::2]))
                else:
                    self.rest.append(line)
        if len({c[0] for c in self.columns}) < len(self.columns):
            raise ValueError('%s: the entries of a column are not together' % name)

    def write(self, name, rowOrder, columnOrder):
        """rowOrder[i] is the old index of the new row i, and so for the columns."""
        position = {self.rows[i][1]: k for k, i in enumerate(rowOrder)}
        position[self.objective] = -1
        with open(name, 'w') as f:
            f.write('NAME %s\nROWS\n N  %s\n' % (self.name, self.objective))
            for i in rowOrder:
                f.write(' %s  %s\n' % self.rows[i])
            f.write('COLUMNS\n')
            inInteger = False
            for k, j in enumerate(columnOrder):
                column, isInteger, entries = self.columns[j]
                if isInteger != inInteger:
                    f.write(" M%d  'MARKER'  '%s'\n" % (k, 'INTORG' if isInteger
                                                       else 'INTEND'))
                    inInteger = isInteger
                for row, value in sorted(entries, key=lambda e: position[e[0]]):
                    f.write(' %s  %s  %s\n' % (column, row, value))
            if inInteger:
                f.write(" MEND  'MARKER'  'INTEND'\n")
            f.writelines(self.rest)


def readAux(name):
    """key -> values, in the order of the file"""
    aux = {}
    with open(name) as f:
        for line in f:
            t = line.split()
            if t:
                aux.setdefault(t[0], []).append(t[1])
    return aux


def permuteAux(aux, rowOrder, columnOrder):
    """The auxiliary data for the new order. MibS needs sorted lower-level indices."""
    lowerCols = [int(j) for j in aux['LC']]
    lowerRows = [int(i) for i in aux['LR']]
    n, m = len(columnOrder), len(rowOrder)
    new = dict(aux)
    if 'IC' in aux:
        # Interdiction: the MPS file has only the lower level, with one column per
        # item, and MibS adds the upper-level variables in the same order. LC and LR
        # are the indices in the problem that MibS builds, the same for every order
        if (lowerCols != list(range(n, 2 * n))
                or lowerRows != list(range(1, m + n + 1))):
            raise ValueError('unexpected indices in an interdiction problem')
        new['LO'] = [aux['LO'][j] for j in columnOrder]
        new['IC'] = [aux['IC'][j] for j in columnOrder]
        return new
    newCol = {j: k for k, j in enumerate(columnOrder)}
    newRow = {i: k for k, i in enumerate(rowOrder)}
    cost = {newCol[j]: c for j, c in zip(lowerCols, aux['LO'])}
    new['LC'] = [str(j) for j in sorted(cost)]
    new['LO'] = [cost[j] for j in sorted(cost)]
    new['LR'] = [str(i) for i in sorted(newRow[i] for i in lowerRows)]
    return new


def main():
    data, orders = path('ID_DATA'), ordersDir()
    for dataset in IBLP + INTERDICTION:
        names = readList(listFile(dataset, 'solved'))
        for p in ORDERS:
            os.makedirs(os.path.join(orders, '%s-p%d' % (dataset, p)), exist_ok=True)
        for name in names:
            source = os.path.join(data, dataset, name)
            mps, aux = Mps(source + '.mps'), readAux(source + '.aux')
            for p in ORDERS:
                rng = random.Random('%s %d' % (name, p))
                rowOrder = list(range(len(mps.rows)))
                columnOrder = list(range(len(mps.columns)))
                rng.shuffle(rowOrder)
                rng.shuffle(columnOrder)
                target = os.path.join(orders, '%s-p%d' % (dataset, p), name)
                mps.write(target + '.mps', rowOrder, columnOrder)
                with open(target + '.aux', 'w') as f:
                    for key, values in permuteAux(aux, rowOrder, columnOrder).items():
                        f.writelines('%s %s\n' % (key, v) for v in values)
        print('%s: %d instances in %d orders' % (dataset, len(names), len(ORDERS)))


if __name__ == '__main__':
    main()
