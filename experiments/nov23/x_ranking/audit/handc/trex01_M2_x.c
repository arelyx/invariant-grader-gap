void assert(int cond) { if (!(cond)) { ERROR : { reach_error(); abort(); } } }
void assume(int cond) { if (!cond) { abort(); } }
long long __r_prev;
int __r_seen = 0;
_Bool __VERIFIER_nondet_bool();
int __VERIFIER_nondet_int();
void f(int d)
{
  int x = __VERIFIER_nondet_int();
  int y = __VERIFIER_nondet_int();
  int k = __VERIFIER_nondet_int();
  int z = 1;
  if (!(k <= 1073741823))
  {
    return;
  }
  L1:
  while (z < k)
  {
    ;
    z = 2 * z;
  }


  ;
  L2:
  {
    __r_seen = 0;
    while ((x > 0) && (y > 0))
    {
      {
        long long __r = (x);
        assert((__r >= 0) && ((!__r_seen) || (__r < __r_prev)));
        __r_prev = __r;
        __r_seen = 1;
      }
      _Bool c = __VERIFIER_nondet_bool();
      if (c)
      {
        P1:
        x = x - d;

        y = __VERIFIER_nondet_bool();
        z = z - 1;
      }
      else
      {
        y = y - d;
      }
    }

  }

}

int main()
{
  _Bool c = __VERIFIER_nondet_bool();
  if (c)
  {
    f(1);
  }
  else
  {
    f(2);
  }
  return 0;
}
