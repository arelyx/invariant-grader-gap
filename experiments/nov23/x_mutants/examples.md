# Wrong mutants that ESBMC accepts at bound 10

2 such mutants; 15 shown, one per program first, random order seed 0.

## bh2017-ex-add_2.c::INVARIANT_MARKER_1 (easy, a_operator: <= -> <)

- source (UAutomizer proved): `m >= 0 && n >= 0 && n <= 60`
- mutant: `((m >= 0) && (n >= 0)) && (n < 60)`
- ESBMC: {1: 'ACCEPT', 2: 'ACCEPT', 5: 'ACCEPT', 10: 'ACCEPT', 20: 'ACCEPT', 50: 'ACCEPT'}; first rejecting bound: none, UAutomizer only (FALSE)

```c
int main()
{
  int m = 0;
  int n = 0;
  while (1)
  {
    INVARIANT_MARKER_1();
    assert(n <= 60);
    if ((bool) rand())
    {
      if ((bool) rand())
      {
        if (m < 60)
        {
          m++;
        }
        else
        {
          m = 0;
        }
      }
    }
    if ((bool) rand())
    {
      if ((bool) rand())
      {
        if (n < 60)
        {
          n++;
        }
        else
        {
          n = 0;
        }
      }
    }
  }

  return 0;
}
```

## bh2017-ex-add_2.c::INVARIANT_MARKER_1 (easy, b_constant: 61 -> 60)

- source (UAutomizer proved): `n < 61`
- mutant: `n < 60`
- ESBMC: {1: 'ACCEPT', 2: 'ACCEPT', 5: 'ACCEPT', 10: 'ACCEPT', 20: 'ACCEPT', 50: 'ACCEPT'}; first rejecting bound: none, UAutomizer only (FALSE)

```c
int main()
{
  int m = 0;
  int n = 0;
  while (1)
  {
    INVARIANT_MARKER_1();
    assert(n <= 60);
    if ((bool) rand())
    {
      if ((bool) rand())
      {
        if (m < 60)
        {
          m++;
        }
        else
        {
          m = 0;
        }
      }
    }
    if ((bool) rand())
    {
      if ((bool) rand())
      {
        if (n < 60)
        {
          n++;
        }
        else
        {
          n = 0;
        }
      }
    }
  }

  return 0;
}
```

