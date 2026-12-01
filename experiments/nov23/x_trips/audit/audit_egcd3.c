#ifndef NULL
#define NULL ((void *)0)
#endif
int __trips = 0;
void assert(int cond)
{
  if (!cond)
  {
    ERROR:
    {
      reach_error();
      abort();
    }

  }
}

void assume(int cond)
{
  if (!cond)
  {
    abort();
  }
}

int main()
{
  int x;
  int y;
  long long a;
  long long b;
  long long p;
  long long q;
  long long r;
  long long s;
  x = __VERIFIER_nondet_int();
  assume((x >= 0) && (x <= 1));
  y = __VERIFIER_nondet_int();
  assume((y >= 0) && (y <= 1));
  assume(x >= 1);
  assume(y >= 1);
  a = x;
  b = y;
  p = 1;
  q = 0;
  r = 0;
  s = 1;
  while (1)
  {
    ;
    if (!(b != 0))
    {
      break;
    }
    long long c;
    long long k;
    c = a;
    k = 0;
    while (1)
    {
      ;
      if (!(c >= b))
      {
        break;
      }
      long long d;
      long long v;
      d = 1;
      v = b;
      __trips = 0;
      while (1)
      {
        assert((++__trips) <= 1);
        if (!(c >= (2 * v)))
        {
          break;
        }
        d = 2 * d;
        v = 2 * v;
      }

      c = c - v;
      k = k + d;
    }

    a = b;
    b = c;
    long long temp;
    temp = p;
    p = q;
    q = temp - (q * k);
    temp = r;
    r = s;
    s = temp - (s * k);
  }

  ;
  return 0;
}

