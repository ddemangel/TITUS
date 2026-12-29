/* Only a leaf primitive is unwound. A branch in the typed IR selects catch. */
static void guard_end(void){
    guard_active=false;
    for(size_t i=0;i<used_slots;i++)if(tracked[i])tracked[i]->tracker=0;
    free(tracked);tracked=NULL;slot_capacity=used_slots=0;
}
static void discard_guard(void){
    guard_active=false;
    for(size_t i=0;i<used_slots;i++){
        Obj *o=tracked[i];if(!o)continue;
        if(o->destroy)o->destroy(o->opaque);
        free(o->items);free(o->bytes);free(o);tracked[i]=NULL;--live_objects;
    }
    guard_end();
}
/* Keep setjmp in the leaf's own frame. Never replace a live jump target. */
#define GUARDED(fallback) do { \
    if(guard_active)fail("nested runtime guard"); \
    if(setjmp(guard_target)){discard_guard();return fallback;} \
    guard_active=true; \
} while(0)
#define SAFE_O(call) GUARDED(rt_string(""));Obj *out=(call);guard_end();return out
#define SAFE_I(call) GUARDED(0);N out=(call);guard_end();return out
Obj *r_zSafeData(Obj *s){SAFE_O(r_zData(s));}
Obj *r_zSafePick(Obj *s,Obj *k){SAFE_O(r_zPick(s,k));}
N r_zSafeInt(Obj *s){SAFE_I(r_zAsInt(s));}
Obj *r_zSafeText(Obj *s){SAFE_O(r_zAsText(s));}
Obj *r_zSafeDecimal(N x,N y){SAFE_O(r_zDecimal(x,y));}
Obj *r_zSafeIndex(Obj *s,N i){SAFE_O(r_zIndex(s,i));}
N r_zSafeItemI(Obj *s,N i){SAFE_I(rt_get_i(s,i));}
Obj *r_zSafeItemO(Obj *s,N i){SAFE_O(rt_get_o(s,i));}
N r_zSafeMath(N x,N y,Obj *op){
    SAFE_I(op->bytes[0]=='+'?add(x,y):op->bytes[0]=='-'?sub(x,y):mul(x,y));
}
Obj *r_zSchemaRead(Obj *q){return r_zSchema(q,2);}
Obj *r_zShowRows(Obj *rows){
    Obj *out=rt_string("[");
    for(N i=0;i<rows->len;i++){
        Obj *row=rows->items[i].o;
        if(i)extend_text(out,", ",2);
        byte_add(out,'[');
        for(N j=0;j<row->len;j++){
            if(j)extend_text(out,", ",2);
            if(row->mask>>j&1)json_quoted(out,row->items[j].o);
            else {Obj *v=to_text(row->items[j].i);extend_text(out,v->bytes,v->len);release(v);}
        }
        byte_add(out,']');
    }
    byte_add(out,']');return out;
}
N r_zFailed(N recover){
    if(caught[0]&&!recover){current_line=caught_line;fail(caught);}
    return caught[0]!=0;
}
Obj *r_zError(void){
    char msg[1200];
    snprintf(msg,sizeof msg,"line %d: %s",caught_line,caught);
    caught[0]=0;return rt_string(msg);
}
N r_zAssert(N ok,Obj *reason){if(!ok)capture_fault(reason->len?reason->bytes:"assertion failed");return ok;}
N r_zDeny(Obj *reason){capture_fault(reason->bytes);return 0;}
N r_zGuardWrite(N on){guard_write=(int)on;return 1;}
N r_zTryBegin(N db,Obj *scope_name,Obj *key){
    if(guard_active)fail("nested runtime guard");
    if(setjmp(guard_target)){discard_guard();once_abort();digest=NULL;return 0;}
    guard_active=true; N ok=rt_begin(db,scope_name,key);guard_end();return ok;
}
Obj *r_zSqlAtom(Obj *o){
    if(o->bytes[0]=='"')return r_zSafeText(o);
    if(isdigit((unsigned char)o->bytes[0])||o->bytes[0]=='-'){
        N value=r_zSafeInt(o);return to_text(value);
    }
    capture_fault("expected text or integer for SQL binding");return rt_string("");
}
