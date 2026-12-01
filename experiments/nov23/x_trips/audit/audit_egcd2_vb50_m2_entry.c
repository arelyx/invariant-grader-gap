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
  long long c;
  long long k;
  long long xy;
  long long yy;
  x = __VERIFIER_nondet_int();
  assume((x >= 0) && (x <= 50));
  y = __VERIFIER_nondet_int();
  assume((y >= 0) && (y <= 50));
  assume(x >= 1);
  assume(y >= 1);
  a = x;
  b = y;
  p = 1;
  q = 0;
  r = 0;
  s = 1;
  c = 0;
  k = 0;
  xy = ((long long) x) * y;
  yy = ((long long) y) * y;
  assume(xy < 2147483647);
  assume(yy < 2147483647);
  while (1)
  {
    ;
    if (!(b != 0))
    {
      break;
    }
    c = a;
    k = 0;
    __trips = 0;
    while (1)
    {
      assert((++__trips) <= 3);
      ;
      if (!(c >= b))
      {
        break;
      }
      c = c - b;
      k = k + 1;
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

  return a;
}

