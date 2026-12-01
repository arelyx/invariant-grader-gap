void assert(int cond) { if (!(cond)) { ERROR : { reach_error(); abort(); } } }
void assume(int cond) { if (!cond) { abort(); } }
long long __r_prev;
int __r_seen = 0;
typedef struct TSLL
{
  struct TSLL *next;
  struct TSLL *inner;
} SLL;
int main()
{
  SLL *list = malloc(sizeof(SLL));
  list->next = NULL;
  ;
  SLL *end = list;
  while (__VERIFIER_nondet_int())
  {
    ;
    end->next = malloc(sizeof(SLL));
    end = end->next;
    end->next = NULL;
    ;
  }

  end = NULL;
  end = list;
  while (NULL != end)
  {
    ;
    int len = 0;
    SLL *inner = end->inner;
    __r_seen = 0;
    while (NULL != inner)
    {
      {
        long long __r = (2 - len);
        assert((__r >= 0) && ((!__r_seen) || (__r < __r_prev)));
        __r_prev = __r;
        __r_seen = 1;
      }
      if (len == 0)
      {
        len = 1;
      }
      else
      {
        len = 2;
      }
      inner = inner->inner;
      if (len == 1)
      {
        inner = inner->inner;
      }
    }

    end = end->next;
  }

  while (NULL != list)
  {
    ;
    end = list->inner;
    if (NULL != end)
    {
      ;
      free(end);
      end = NULL;
    }
    end = list->next;
    free(list);
    list = end;
  }

  return 0;
}