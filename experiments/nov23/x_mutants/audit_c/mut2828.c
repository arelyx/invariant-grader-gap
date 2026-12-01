#ifndef NULL
#define NULL ((void *)0)
#endif
void assert(int cond) { if (!(cond)) { ERROR : { reach_error(); abort(); } } }
void assume(int cond) { if (!cond) { abort(); } }
int main()
{
  int i;
  int sn = 0;
  for (i = 1; i <= 8; i++)
  {
    assert(((i >= 9) && (sn == 16)) || ((i < 9) && ((2 * (sn - 1)) == sn)));
    sn = sn + 2;
  }

  ;
}