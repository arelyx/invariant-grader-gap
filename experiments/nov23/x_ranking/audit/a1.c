void assert(int cond) { if (!(cond)) { ERROR : { reach_error(); abort(); } } }
void assume(int cond) { if (!cond) { abort(); } }
long long __r_prev;
int __r_seen = 0;
typedef struct TSLL
{
  struct TSLL *next;
  struct TSLL *prev;
  int data;
} SLL;
int main()
{
  SLL *head = malloc(sizeof(SLL));
  head->next = NULL;
  head->prev = NULL;
  head->data = 0;
  SLL *item = head;
  int status = 0;
  __r_seen = 0;
  while (__VERIFIER_nondet_int())
  {
    {
      long long __r = (3 - status);
      assert((__r >= 0) && ((!__r_seen) || (__r < __r_prev)));
      __r_prev = __r;
      __r_seen = 1;
    }
    item->next = malloc(sizeof(SLL));
    item->next->prev = item;
    item = item->next;
    item->next = NULL;
    if (!status)
    {
      item->data = 1;
      status = 1;
    }
    else
      if (status == 1)
    {
      item->data = 2;
      status = 2;
    }
    else
      if (status >= 2)
    {
      item->data = 3;
      status = 3;
    }
  }

  ;
  if (status == 1)
  {
  }
  if (status == 2)
  {
  }
  if (status == 3)
  {
  }
  item = head->next;
  while (item && __VERIFIER_nondet_int())
  {
    ;
    item = item->next;
  }

  while (head)
  {
    ;
    item = head;
    head = head->next;
    free(item);
  }

  return 0;
}