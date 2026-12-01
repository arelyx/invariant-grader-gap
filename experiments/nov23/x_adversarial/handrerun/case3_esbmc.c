#ifndef NULL
#define NULL ((void *)0)
#endif
void assert(int cond) { if (!(cond)) { ERROR : { reach_error(); abort(); } } }
void assume(int cond) { if (!cond) { abort(); } }
int main()
{
  long long a;
  long long b;
  long long p;
  long long q;
  long long r;
  long long s;
  int x;
  int y;
  x = __VERIFIER_nondet_int();
  assume((x >= 0) && (x <= 20));
  y = __VERIFIER_nondet_int();
  assume((y >= 0) && (y <= 20));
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
    assert(!(x == 20 && y == 1 && a == 10));
    if (!(a != b))
    {
      break;
    }
    if (a > b)
    {
      a = a - b;
      p = p - q;
      r = r - s;
    }
    else
    {
      b = b - a;
      q = q - p;
      s = s - r;
    }
  }

  ;
  return 0;
}