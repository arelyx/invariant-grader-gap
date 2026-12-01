void assert(int cond) { if (!(cond)) { ERROR : { reach_error(); abort(); } } }
void assume(int cond) { if (!cond) { abort(); } }
int counter = 0;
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
  y = __VERIFIER_nondet_int();
  assume(x >= 1);
  assume(y >= 1);
  a = x;
  b = y;
  p = 1;
  q = 0;
  r = 0;
  s = 1;
  while ((counter++) < 50)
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
    while ((counter++) < 50)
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
      while ((counter++) < 50)
      {
        assert(d < 1024);
        ;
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

  return 0;
}