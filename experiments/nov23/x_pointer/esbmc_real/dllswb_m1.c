#ifndef NULL
#define NULL ((void *)0)
#endif
void assert(int cond) { if (!(cond)) { ERROR : { reach_error(); abort(); } } }
void assume(int cond) { if (!cond) { abort(); } }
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
  SLL *x = head;
  while (__VERIFIER_nondet_int())
  {
    assert(0 < x);
    x->next = malloc(sizeof(SLL));
    x->next->prev = x;
    x = x->next;
    x->data = 0;
    x->next = NULL;
  }

  if (__VERIFIER_nondet_int())
  {
    x = malloc(sizeof(SLL));
    x->data = 1;
    x->next = head;
    x->prev = NULL;
    head = x;
  }
  else
  {
    x = head;
    while (x->next != NULL)
    {
      ;
      if (__VERIFIER_nondet_int())
      {
        break;
      }
      x = x->next;
    }

    SLL *y = x->next;
    x->next = malloc(sizeof(SLL));
    x->data = 1;
    x->next = y;
    if (y != NULL)
    {
      x->prev = y->prev;
      y->prev = x;
    }
  }
  x = head;
  while (x->data != 1)
  {
    ;
    x = x->next;
  }

  x = x->next;
  while (x)
  {
    ;
    if (x->data == 1)
    {
      ;
    }
    x = x->next;
  }

  x = head;
  while (x != NULL)
  {
    ;
    head = x;
    x = x->next;
    free(head);
  }

  return 0;
}