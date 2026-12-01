#ifndef NULL
#define NULL ((void *)0)
#endif
void assert(int cond) { if (!(cond)) { ERROR : { reach_error(); abort(); } } }
void assume(int cond) { if (!cond) { abort(); } }
typedef enum 
{
  RED,
  BLACK
} Colour;
typedef struct TSLL
{
  struct TSLL *next;
  struct TSLL *prev;
  Colour colour;
} SLL;
int main()
{
  SLL *list = malloc(sizeof(SLL));
  list->next = NULL;
  list->prev = NULL;
  list->colour = BLACK;
  SLL *end = list;
  while (__VERIFIER_nondet_int())
  {
    ;
    end->next = malloc(sizeof(SLL));
    end->next->prev = end;
    end = end->next;
    end->next = NULL;
    if (__VERIFIER_nondet_int())
    {
      end->colour = BLACK;
    }
    else
    {
      end->colour = RED;
      end->next = malloc(sizeof(SLL));
      end->next->prev = end;
      end = end->next;
      end->next = NULL;
      end->colour = BLACK;
    }
  }

  end = NULL;
  end = list;
  while (NULL != end)
  {
    ;
    if (RED == end->colour)
    {
      end = end->next;
      end = end->next;
    }
    ;
    end = end->next;
  }

  while (NULL != list)
  {
    assert(0 <= list);
    if (RED == list->colour)
    {
      end = list->next;
      free(list);
      list = end->next;
      free(end);
    }
    else
    {
      end = list->next;
      free(list);
      list = end;
    }
  }

  return 0;
}