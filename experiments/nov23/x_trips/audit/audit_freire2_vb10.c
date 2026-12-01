#ifndef NULL
#define NULL ((void *)0)
#endif
int __trips = 0;
void assert(int cond) { if (!(cond)) { ERROR : { reach_error(); abort(); } } }
void assume(int cond) { if (!cond) { abort(); } }
int main()
{
  int r;
  double a;
  double x;
  double s;
  a = __VERIFIER_nondet_double();
  assume((a >= 0) && (a <= 10));
  x = a;
  s = 3.25;
  r = 1;
  while (1)
  {
    assert(++__trips <= 2);
    if (!((x - s) > 0.0))
    {
      break;
    }
    x = x - s;
    s = (s + (6 * r)) + 3;
    r = r + 1;
  }

  ;
  return 0;
}