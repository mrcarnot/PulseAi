/*
 * ANTLR 4 grammar for PulseRules.
 *
 * The same language as ../grammar.ebnf and the hand-written parser in
 * ../pulserules/parser.py. tests/test_antlr_grammar.py checks that both accept
 * and reject the same inputs.
 */
grammar PulseRules;

// ----- parser rules --------------------------------------------------------

program          : ruleDecl* EOF ;

// Entry point for one expression (matches parse_expression in parser.py).
singleExpression : expr EOF ;

ruleDecl         : 'rule' IDENT ('priority' INT)? ':'
                   'when' expr
                   'then' action (',' action)* ';' ;

action           : IDENT '(' arguments? ')' ;
arguments        : expr (',' expr)* ;

// Precedence is encoded by the chain of rules, lowest first.
expr             : orExpr ;
orExpr           : andExpr ('or' andExpr)* ;
andExpr          : notExpr ('and' notExpr)* ;
notExpr          : 'not' notExpr                                   # negation
                 | comparison                                      # plainComparison
                 ;
comparison       : additive (cmpOp additive)? ;                    // not chainable
cmpOp            : '==' | '!=' | '<' | '<=' | '>' | '>='
                 | 'contains' | 'starts_with' | 'matches' | 'in' ;
additive         : term (addOp term)* ;
addOp            : '+' | '-' ;
term             : unary (mulOp unary)* ;
mulOp            : '*' | '/' ;
unary            : '-' unary                                       # minus
                 | primary                                         # plainPrimary
                 ;
primary          : (INT | DECIMAL)                                 # numberLiteral
                 | STRING                                          # stringLiteral
                 | ('true' | 'false')                              # booleanLiteral
                 | 'null'                                          # nullLiteral
                 | IDENT '(' arguments? ')'                        # call
                 | IDENT                                           # field
                 | '[' arguments? ']'                              # listLiteral
                 | '(' expr ')'                                    # bracketed
                 ;

// ----- lexer rules ---------------------------------------------------------
// Keywords are the quoted literals above; ANTLR gives them priority over IDENT.

INT     : DIGIT+ ;
DECIMAL : DIGIT+ '.' DIGIT+ ;
STRING  : '"' ( ~["\\\n] | '\\' [\\"nt] )* '"' ;
IDENT   : [A-Za-z_] [A-Za-z0-9_]* ;
COMMENT : '#' ~[\n]* -> skip ;
WS      : [ \t\r\n]+ -> skip ;

fragment DIGIT : [0-9] ;
