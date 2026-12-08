(function(){
  // 首頁篩選：年級／題型／科目
  var chips=document.querySelectorAll('.chip');
  if(chips.length){
    var state={grade:'',type:'',subject:''};
    var cards=[].slice.call(document.querySelectorAll('.card'));
    var days=[].slice.call(document.querySelectorAll('.day'));
    var count=document.getElementById('fcount'),empty=document.getElementById('empty');
    function apply(){
      var shown=0;
      cards.forEach(function(c){
        var ok=(!state.grade||c.dataset.grade.split(' ').indexOf(state.grade)>-1)&&
               (!state.type||c.dataset.type===state.type)&&
               (!state.subject||c.dataset.subject.split(' ').indexOf(state.subject)>-1);
        c.hidden=!ok; if(ok)shown++;
      });
      days.forEach(function(d){d.hidden=!d.querySelector('.card:not([hidden])');});
      count.textContent='符合條件：'+shown+' 題（共 '+cards.length+' 題）';
      empty.hidden=shown>0;
      try{sessionStorage.setItem('f',JSON.stringify(state));}catch(e){}
    }
    function sync(){chips.forEach(function(b){b.classList.toggle('on',state[b.dataset.key]===b.dataset.val);});}
    chips.forEach(function(b){b.addEventListener('click',function(){state[b.dataset.key]=b.dataset.val;sync();apply();});});
    try{var s=JSON.parse(sessionStorage.getItem('f')||'null');if(s)state=s;}catch(e){}
    sync();apply();
  }
  // 題目：核對答案（只顯示正確選項字母，不顯示解析）
  document.querySelectorAll('.q').forEach(function(q){
    var ans=q.dataset.ans,res=q.querySelector('.res'),chk=q.querySelector('.chk'),rst=q.querySelector('.rst');
    var inputs=q.querySelectorAll('input');
    chk.addEventListener('click',function(){
      var sel=q.querySelector('input:checked');
      if(!sel){res.className='res warn';res.textContent='請先選一個答案，再核對。';return;}
      q.querySelectorAll('.opt').forEach(function(o){o.classList.remove('right','wrong');});
      var mine=sel.closest('.opt');
      if(sel.value===ans){mine.classList.add('right');res.className='res ok';res.textContent='答對了！正確答案是 '+ans+'。';}
      else{mine.classList.add('wrong');res.className='res no';res.textContent='再想想～正確答案是 '+ans+'。';}
      rst.hidden=false;
    });
    rst.addEventListener('click',function(){
      inputs.forEach(function(i){i.checked=false;});
      q.querySelectorAll('.opt').forEach(function(o){o.classList.remove('right','wrong');});
      res.textContent='';res.className='res';rst.hidden=true;
    });
  });
})();
