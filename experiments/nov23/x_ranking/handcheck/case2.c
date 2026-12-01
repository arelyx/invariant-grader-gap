void assert(int cond) { if (!(cond)) { ERROR : { reach_error(); abort(); } } }
void assume(int cond) { if (!cond) { abort(); } }
long long __r_prev;
int __r_seen = 0;
void *malloc(unsigned int size);
int N;
int main()
{
  N = __VERIFIER_nondet_int();
  if (N <= 0)
  {
    return 1;
  }
  assume(N <= (2147483647 / (sizeof(int))));
  int i;
  int *a = malloc((sizeof(int)) * N);
  __r_seen = 0;
  for (i = 0; i < N; i++)
  {
    {
      long long __r = (N - i);
      assert((__r >= 0) && ((!__r_seen) || (__r < __r_prev)));
      __r_prev = __r;
      __r_seen = 1;
    }
    a[i] = 0;
  }

  for (i = 0; i < N; i++)
  {
    ;
    if ((N % 2) == 1)
    {
      a[i] = a[i] + 2;
    }
    else
    {
      a[i] = a[i] + 1;
    }
  }

  for (i = 0; i < N; i++)
  {
    ;
    ;
  }

  return 1;
}